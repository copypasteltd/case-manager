-- Optional literal template files. Preserve every prior migration, template,
-- project, receipt and snapshot; only newly selected file-bearing templates queue work.
CREATE TABLE project_initializations (
 org_id uuid NOT NULL, project_id uuid NOT NULL, template_id uuid NOT NULL,
 template_revision bigint NOT NULL CHECK(template_revision>0), template_hash text NOT NULL CHECK(template_hash~'^[a-f0-9]{64}$'),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0), state text NOT NULL CHECK(state IN('pending','complete','partial_failed')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(org_id,project_id), FOREIGN KEY(org_id,project_id) REFERENCES projects(org_id,id),
 FOREIGN KEY(org_id,template_id) REFERENCES project_templates(org_id,id)
);
CREATE TABLE project_template_files (
 id uuid PRIMARY KEY, org_id uuid NOT NULL, project_id uuid NOT NULL, ordinal integer NOT NULL CHECK(ordinal BETWEEN 1 AND 20),
 key text NOT NULL CHECK(key~'^[a-z][a-z0-9-]{0,63}$'), folder_id uuid NOT NULL, folder_version bigint NOT NULL CHECK(folder_version>0),
 name text NOT NULL, name_key text NOT NULL, media_type text NOT NULL CHECK(media_type IN('text/plain','text/markdown')),
 content text NOT NULL CHECK(octet_length(content) BETWEEN 1 AND 49152), size_bytes bigint NOT NULL CHECK(size_bytes BETWEEN 1 AND 49152),
 sha256 text NOT NULL CHECK(sha256~'^[a-f0-9]{64}$'), classification text NOT NULL,
 state text NOT NULL CHECK(state IN('pending','processing','complete','failed','needs_reauthorization')),
 current_attempt_id uuid, error_code text CHECK(error_code~'^[A-Z][A-Z0-9_]{1,79}$'), file_id uuid, file_version_id uuid,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(org_id,id), UNIQUE(org_id,project_id,key), UNIQUE(org_id,project_id,ordinal), UNIQUE(org_id,folder_id,name_key,project_id),
 FOREIGN KEY(org_id,project_id) REFERENCES project_initializations(org_id,project_id),
 FOREIGN KEY(org_id,folder_id) REFERENCES folders(org_id,id), FOREIGN KEY(org_id,file_id) REFERENCES files(org_id,id),
 FOREIGN KEY(org_id,file_version_id) REFERENCES file_versions(org_id,id),
 CHECK(octet_length(content)=size_bytes), CHECK((state='complete')=(file_id IS NOT NULL AND file_version_id IS NOT NULL)),
 CHECK(state='complete' OR (file_id IS NULL AND file_version_id IS NULL)), CHECK(state<>'complete' OR error_code IS NULL)
);
CREATE TABLE project_template_file_attempts (
 id uuid PRIMARY KEY, org_id uuid NOT NULL, item_id uuid NOT NULL, attempt integer NOT NULL CHECK(attempt BETWEEN 1 AND 100),
 actor_id uuid NOT NULL, session_id uuid NOT NULL, source_channel text NOT NULL CHECK(source_channel IN('web','android','wechat','douyin')),
 actor_auth_version bigint NOT NULL CHECK(actor_auth_version>0), org_auth_version bigint NOT NULL CHECK(org_auth_version>0),
 state text NOT NULL CHECK(state IN('pending','processing','complete','failed','needs_reauthorization')),
 upload_id uuid, step bigint NOT NULL DEFAULT 1 CHECK(step>0), job_id uuid,
 expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(org_id,id), UNIQUE(org_id,item_id,attempt), UNIQUE(org_id,upload_id),
 FOREIGN KEY(org_id,item_id) REFERENCES project_template_files(org_id,id),
 FOREIGN KEY(org_id,actor_id) REFERENCES users(org_id,id), FOREIGN KEY(org_id,session_id) REFERENCES sessions(org_id,id),
 FOREIGN KEY(org_id,upload_id) REFERENCES upload_sessions(org_id,id), FOREIGN KEY(job_id) REFERENCES jobs(id),
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '48 hours')
);
ALTER TABLE project_template_files ADD FOREIGN KEY(org_id,current_attempt_id) REFERENCES project_template_file_attempts(org_id,id);
CREATE TABLE project_initialization_events (
 id uuid PRIMARY KEY, org_id uuid NOT NULL, project_id uuid NOT NULL, version bigint NOT NULL CHECK(version>0),
 kind text NOT NULL CHECK(kind IN('created','retried','progress','failed','completed')), actor_id uuid, job_id uuid,
 reason text NOT NULL CHECK(length(reason)<=200), error_code text CHECK(error_code~'^[A-Z][A-Z0-9_]{1,79}$'),
 snapshot jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(org_id,id), UNIQUE(org_id,project_id,version),
 FOREIGN KEY(org_id,project_id) REFERENCES project_initializations(org_id,project_id),
 FOREIGN KEY(org_id,actor_id) REFERENCES users(org_id,id), FOREIGN KEY(job_id) REFERENCES jobs(id)
);
CREATE INDEX project_initialization_history ON project_initialization_events(org_id,project_id,created_at DESC,id DESC);
CREATE INDEX project_template_attempt_jobs ON project_template_file_attempts(org_id,job_id) WHERE state IN('pending','processing');
CREATE TRIGGER project_initialization_event_immutable BEFORE UPDATE OR DELETE ON project_initialization_events FOR EACH ROW EXECUTE FUNCTION reject_immutable_change();
CREATE FUNCTION guard_project_initialization() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'initialization history cannot be removed' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND ((NEW.org_id,NEW.project_id,NEW.template_id,NEW.template_revision,NEW.template_hash,NEW.created_at)
 IS DISTINCT FROM (OLD.org_id,OLD.project_id,OLD.template_id,OLD.template_revision,OLD.template_hash,OLD.created_at) OR NEW.version<>OLD.version+1 OR OLD.state='complete') THEN
 RAISE EXCEPTION 'initialization identity and completed result are immutable' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END;$$;
CREATE TRIGGER project_initialization_guard BEFORE UPDATE OR DELETE ON project_initializations FOR EACH ROW EXECUTE FUNCTION guard_project_initialization();
CREATE FUNCTION guard_project_template_file() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'template file source cannot be removed' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND ((NEW.id,NEW.org_id,NEW.project_id,NEW.ordinal,NEW.key,NEW.folder_id,NEW.folder_version,NEW.name,NEW.name_key,NEW.media_type,NEW.content,NEW.size_bytes,NEW.sha256,NEW.classification,NEW.created_at)
 IS DISTINCT FROM (OLD.id,OLD.org_id,OLD.project_id,OLD.ordinal,OLD.key,OLD.folder_id,OLD.folder_version,OLD.name,OLD.name_key,OLD.media_type,OLD.content,OLD.size_bytes,OLD.sha256,OLD.classification,OLD.created_at) OR OLD.state='complete') THEN
 RAISE EXCEPTION 'template file source and completed provenance are immutable' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END;$$;
CREATE TRIGGER project_template_file_guard BEFORE UPDATE OR DELETE ON project_template_files FOR EACH ROW EXECUTE FUNCTION guard_project_template_file();
CREATE FUNCTION guard_project_template_file_attempt() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'template file attempt cannot be removed' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND ((NEW.id,NEW.org_id,NEW.item_id,NEW.attempt,NEW.actor_id,NEW.session_id,NEW.source_channel,NEW.actor_auth_version,NEW.org_auth_version,NEW.expires_at,NEW.created_at)
 IS DISTINCT FROM (OLD.id,OLD.org_id,OLD.item_id,OLD.attempt,OLD.actor_id,OLD.session_id,OLD.source_channel,OLD.actor_auth_version,OLD.org_auth_version,OLD.expires_at,OLD.created_at)
 OR OLD.state IN('complete','failed','needs_reauthorization') OR (OLD.upload_id IS NOT NULL AND NEW.upload_id IS DISTINCT FROM OLD.upload_id) OR NEW.step<OLD.step) THEN
 RAISE EXCEPTION 'template attempt identity, original authority and terminal state are immutable' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END;$$;
CREATE TRIGGER project_template_attempt_guard BEFORE UPDATE OR DELETE ON project_template_file_attempts FOR EACH ROW EXECUTE FUNCTION guard_project_template_file_attempt();
CREATE FUNCTION validate_project_template_file_binding() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE i project_template_files; a project_template_file_attempts; u upload_sessions; v file_versions;
BEGIN
 IF TG_TABLE_NAME='project_template_files' THEN SELECT * INTO i FROM project_template_files WHERE id=NEW.id;
 ELSE SELECT f.* INTO i FROM project_template_files f WHERE f.org_id=NEW.org_id AND f.id=NEW.item_id; END IF;
 SELECT * INTO a FROM project_template_file_attempts WHERE org_id=i.org_id AND id=i.current_attempt_id;
 IF a.id IS NULL OR a.item_id<>i.id OR a.state<>i.state THEN RAISE EXCEPTION 'template file requires its current exact attempt' USING ERRCODE='23514'; END IF;
 IF a.upload_id IS NOT NULL THEN
  SELECT * INTO u FROM upload_sessions WHERE org_id=i.org_id AND id=a.upload_id;
  IF u.id IS NULL OR u.owner_id<>a.actor_id OR u.source_channel<>a.source_channel OR u.target_folder_id<>i.folder_id
   OR u.classification IS DISTINCT FROM i.classification OR u.name<>i.name OR u.media_type<>i.media_type OR u.size_bytes<>i.size_bytes
   OR u.source_fingerprint<>'source-sha256-v2:'||i.sha256 OR u.file_id IS NOT NULL OR u.base_version_id IS NOT NULL THEN
   RAISE EXCEPTION 'template file upload differs from fixed source' USING ERRCODE='23514'; END IF;
 END IF;
 IF i.state='complete' THEN
  SELECT * INTO v FROM file_versions WHERE org_id=i.org_id AND id=i.file_version_id;
  IF u.id IS NULL OR u.state<>'committed' OR u.committed_version_id<>i.file_version_id OR u.scan_state<>'clean'
   OR v.id IS NULL OR v.file_id<>i.file_id OR v.sha256<>i.sha256 OR v.size_bytes<>i.size_bytes OR v.seq<>1 OR v.base_version_id IS NOT NULL
   OR v.scan_state<>'clean' OR v.source<>'upload' THEN
   RAISE EXCEPTION 'template completion requires exact ordinary clean first-version receipt' USING ERRCODE='23514'; END IF;
 END IF;
 RETURN NULL;
END;$$;
CREATE CONSTRAINT TRIGGER project_template_file_binding AFTER INSERT OR UPDATE ON project_template_files DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION validate_project_template_file_binding();
CREATE CONSTRAINT TRIGGER project_template_attempt_binding AFTER INSERT OR UPDATE ON project_template_file_attempts DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION validate_project_template_file_binding();
CREATE FUNCTION validate_project_initialization_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE h project_initializations; expected text;
BEGIN
 SELECT * INTO h FROM project_initializations WHERE org_id=NEW.org_id AND project_id=NEW.project_id;
 SELECT CASE WHEN bool_and(state='complete') THEN 'complete' WHEN bool_or(state IN('failed','needs_reauthorization')) THEN 'partial_failed' ELSE 'pending' END
 INTO expected FROM project_template_files WHERE org_id=h.org_id AND project_id=h.project_id;
 IF expected IS NULL OR h.state<>expected OR NOT EXISTS(SELECT 1 FROM project_initialization_events e WHERE e.org_id=h.org_id AND e.project_id=h.project_id AND e.version=h.version
 AND e.snapshot->>'project_id'=h.project_id::text AND (e.snapshot->>'version')::bigint=h.version AND e.snapshot->>'state'=h.state AND e.snapshot->>'can_retry'='false'
 AND e.snapshot->'items'=(SELECT jsonb_agg(jsonb_build_object('id',f.id,'key',f.key,'folder_id',f.folder_id,'name',f.name,'media_type',f.media_type,'size_bytes',f.size_bytes::text,'sha256',f.sha256,'state',f.state,'error_code',f.error_code,'upload_id',a.upload_id,'file_id',f.file_id,'file_version_id',f.file_version_id) ORDER BY f.ordinal) FROM project_template_files f JOIN project_template_file_attempts a ON a.org_id=f.org_id AND a.id=f.current_attempt_id WHERE f.org_id=h.org_id AND f.project_id=h.project_id)) THEN
 RAISE EXCEPTION 'initialization requires complete current immutable event' USING ERRCODE='23514'; END IF;
 IF NOT EXISTS(SELECT 1 FROM projects p WHERE p.org_id=h.org_id AND p.id=h.project_id AND p.initialization_state=h.state) THEN
 RAISE EXCEPTION 'project initialization projection mismatch' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END;$$;
CREATE CONSTRAINT TRIGGER project_initialization_consistency AFTER INSERT OR UPDATE ON project_initializations DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION validate_project_initialization_event();
CREATE CONSTRAINT TRIGGER project_template_item_consistency AFTER INSERT OR UPDATE ON project_template_files DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION validate_project_initialization_event();
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='copypaste_app') THEN
 GRANT SELECT,INSERT,UPDATE ON project_initializations,project_template_files,project_template_file_attempts TO copypaste_app;
 GRANT SELECT,INSERT ON project_initialization_events TO copypaste_app;
 REVOKE DELETE ON project_initializations,project_template_files,project_template_file_attempts,project_initialization_events FROM copypaste_app;
 REVOKE UPDATE ON project_initialization_events FROM copypaste_app;
END IF; END;$$;
