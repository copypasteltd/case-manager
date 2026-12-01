package main

import (
	"context"
	"errors"
	"log/slog"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/files"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/platform"
	"copypaste.hk/platform/internal/project"
	"copypaste.hk/platform/internal/storageconfig"
	"copypaste.hk/platform/migrations"
)

func runProjectTemplateWorker(ctx context.Context, logger *slog.Logger) error {
	cfg, err := platform.LoadWorkerConfig()
	if err != nil {
		return &startupError{err.Error()}
	}
	backend, err := storageconfig.LoadAPI()
	if err != nil {
		return &startupError{err.Error()}
	}
	writer, err := storageconfig.LoadProjectTemplateWriter()
	if err != nil {
		return &startupError{err.Error()}
	}
	if backend == nil || writer == nil {
		return &startupError{"project template worker requires explicit upload and dedicated template draft identities"}
	}
	db, err := platform.OpenDatabase(ctx, cfg.DatabaseURL)
	if err != nil {
		return err
	}
	defer db.Close()
	if err = migrations.CheckCompiled(ctx, db); err != nil {
		return &startupError{"project template worker requires matching database migrations"}
	}
	commands := platform.Commands{DB: db}
	uploads := &files.UploadService{Files: &files.Service{DB: db, Commands: commands}, Queue: jobqueue.Queue{DB: db}, Backend: backend}
	projects := &project.Service{DB: db, Commands: commands}
	worker := project.TemplateFileWorker{Projects: projects, Uploads: uploads, Writer: writer}
	queue := jobqueue.Queue{DB: db}
	owner := "project-template." + core.NewID()
	logger.Info("project template worker started", "owner", owner)
	var sweepAt time.Time
	for ctx.Err() == nil {
		if time.Now().After(sweepAt) {
			if err = worker.Sweep(ctx); err != nil && ctx.Err() == nil {
				logger.Warn("project template sweep failed", "code", core.PublicError(err).Code)
			}
			sweepAt = time.Now().Add(30 * time.Second)
		}
		job, claimErr := queue.Claim(ctx, project.TemplateFileJobKinds, project.TemplateFileLane, owner, 2*time.Minute)
		if claimErr != nil && ctx.Err() == nil {
			logger.Warn("project template claim failed", "code", core.PublicError(claimErr).Code)
		}
		if job != nil {
			work, cancel := context.WithTimeout(ctx, 90*time.Second)
			processErr := worker.Process(work, *job)
			cancel()
			if processErr != nil && ctx.Err() == nil {
				if receiptErr := worker.Fail(ctx, *job, processErr); receiptErr != nil {
					logger.Warn("project template failure receipt rejected", "code", core.PublicError(receiptErr).Code)
				}
				logger.Warn("project template step failed", "job_id", job.ID, "code", core.PublicError(processErr).Code)
			}
			continue
		}
		select {
		case <-ctx.Done():
			if errors.Is(ctx.Err(), context.Canceled) {
				return nil
			}
			return ctx.Err()
		case <-time.After(time.Second):
		}
	}
	return nil
}
