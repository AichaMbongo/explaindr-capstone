-- Additive, explicit migration. Existing users/patients/screenings stay intact.
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE screening_sessions (
 session_id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES patients(id),
 clinician_id INTEGER NOT NULL REFERENCES users(id), screening_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed'))
);
CREATE TABLE retinal_images (
 image_id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES screening_sessions(session_id),
 eye_laterality TEXT NOT NULL CHECK(eye_laterality IN ('OD','OS')),
 image_bytes BLOB NOT NULL, image_hash TEXT NOT NULL, media_type TEXT NOT NULL,
 quality_status TEXT NOT NULL DEFAULT 'not_evaluated', uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE model_versions (
 model_version_id INTEGER PRIMARY KEY, version_label TEXT UNIQUE NOT NULL,
 model_name TEXT NOT NULL, checkpoint_hash TEXT NOT NULL,
 preprocessing_version TEXT NOT NULL, label_mapping_version TEXT NOT NULL
);
CREATE TABLE assessments (
 assessment_id INTEGER PRIMARY KEY, image_id INTEGER NOT NULL REFERENCES retinal_images(image_id),
 model_version_id INTEGER NOT NULL REFERENCES model_versions(model_version_id),
 requested_by INTEGER NOT NULL REFERENCES users(id), revision_number INTEGER NOT NULL CHECK(revision_number>0),
 predicted_grade INTEGER CHECK(predicted_grade BETWEEN 0 AND 4), probability_scores TEXT,
 status TEXT NOT NULL CHECK(status IN ('completed','failed')),
 failure_reason TEXT, result_payload TEXT, assessed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(image_id,revision_number),
 CHECK((status='completed' AND predicted_grade IS NOT NULL AND probability_scores IS NOT NULL)
 OR (status='failed' AND predicted_grade IS NULL AND probability_scores IS NULL))
);
CREATE TABLE clinical_actions (
 action_id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES assessments(assessment_id),
 clinician_id INTEGER NOT NULL REFERENCES users(id), clinical_assessment TEXT NOT NULL,
 notes TEXT NOT NULL DEFAULT '', next_steps TEXT NOT NULL DEFAULT '',
 recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE audit_events (
 event_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), event_type TEXT NOT NULL,
 object_type TEXT NOT NULL, object_id INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER immutable_assessment_update BEFORE UPDATE ON assessments BEGIN SELECT RAISE(ABORT,'Assessment revisions are immutable'); END;
CREATE TRIGGER immutable_assessment_delete BEFORE DELETE ON assessments BEGIN SELECT RAISE(ABORT,'Assessment revisions are immutable'); END;
CREATE TRIGGER immutable_action_update BEFORE UPDATE ON clinical_actions BEGIN SELECT RAISE(ABORT,'Clinical actions are append-only'); END;
CREATE TRIGGER immutable_action_delete BEFORE DELETE ON clinical_actions BEGIN SELECT RAISE(ABORT,'Clinical actions are append-only'); END;
CREATE TRIGGER immutable_image_update BEFORE UPDATE ON retinal_images BEGIN SELECT RAISE(ABORT,'Images are immutable'); END;
CREATE TRIGGER immutable_image_delete BEFORE DELETE ON retinal_images BEGIN SELECT RAISE(ABORT,'Images are immutable'); END;
CREATE TRIGGER immutable_model_update BEFORE UPDATE ON model_versions BEGIN SELECT RAISE(ABORT,'Model provenance is immutable'); END;
CREATE TRIGGER immutable_model_delete BEFORE DELETE ON model_versions BEGIN SELECT RAISE(ABORT,'Model provenance is immutable'); END;
INSERT INTO schema_migrations(version) VALUES(1);
