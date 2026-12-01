package project

import "time"

type InitializationItem struct {
	ID             string  `json:"id"`
	Key            string  `json:"key"`
	FolderID       string  `json:"folder_id"`
	Name           string  `json:"name"`
	MediaType      string  `json:"media_type"`
	SizeBytes      string  `json:"size_bytes"`
	SHA256         string  `json:"sha256"`
	State          string  `json:"state"`
	ErrorCode      *string `json:"error_code"`
	UploadID       *string `json:"upload_id"`
	FileID         *string `json:"file_id"`
	FileVersionID  *string `json:"file_version_id"`
	content        string
	folderVersion  int64
	classification string
	attemptID      string
}
type Initialization struct {
	ProjectID string               `json:"project_id"`
	Version   int64                `json:"version"`
	BasisHash string               `json:"basis_hash"`
	State     string               `json:"state"`
	Items     []InitializationItem `json:"items"`
	CanRetry  bool                 `json:"can_retry"`
}
type InitializationRetry struct {
	ExpectedVersion int64  `json:"expected_version"`
	BasisHash       string `json:"basis_hash"`
	Reason          string `json:"reason"`
}
type InitializationEvent struct {
	ID        string         `json:"id"`
	ProjectID string         `json:"project_id"`
	Version   int64          `json:"version"`
	Kind      string         `json:"kind"`
	ActorID   *string        `json:"actor_id"`
	Reason    string         `json:"reason"`
	ErrorCode *string        `json:"error_code"`
	Snapshot  Initialization `json:"snapshot"`
	CreatedAt time.Time      `json:"created_at"`
}
