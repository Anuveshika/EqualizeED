locals {
  services = toset([
    "aiplatform.googleapis.com", "run.googleapis.com", "firestore.googleapis.com",
    "pubsub.googleapis.com", "storage.googleapis.com", "modelarmor.googleapis.com",
    "cloudtrace.googleapis.com", "logging.googleapis.com", "secretmanager.googleapis.com"
  ])
}

resource "google_project_service" "required" {
  for_each = local.services
  project = var.project_id
  service = each.value
  disable_on_destroy = false
}

data "google_project" "current" {
  project_id = var.project_id
}

resource "google_service_account" "orchestrator" {
  account_id = "equalizeed-orchestrator"
  display_name = "EqualizeED Orchestrator"
}

resource "google_service_account" "pubsub_invoker" {
  account_id = "equalizeed-pubsub-invoker"
  display_name = "EqualizeED Pub/Sub push identity"
}

resource "google_project_iam_member" "runtime_roles" {
  for_each = toset([
    "roles/aiplatform.user", "roles/datastore.user", "roles/pubsub.publisher",
    "roles/modelarmor.user", "roles/logging.logWriter", "roles/cloudtrace.agent"
  ])
  project = var.project_id
  role = each.value
  member = "serviceAccount:${google_service_account.orchestrator.email}"
}

resource "google_firestore_database" "cases" {
  project = var.project_id
  name = "equalizeed"
  location_id = var.region
  type = "FIRESTORE_NATIVE"
  deletion_policy = "ABANDON"
  depends_on = [google_project_service.required]
}

resource "google_storage_bucket" "evidence" {
  name = "${var.project_id}-equalizeed-evidence"
  location = var.region
  uniform_bucket_level_access = true
  public_access_prevention = "enforced"
  versioning {
    enabled = true
  }
  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket_iam_member" "orchestrator_evidence" {
  bucket = google_storage_bucket.evidence.name
  role = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.orchestrator.email}"
}

resource "google_pubsub_topic" "case_events" {
  name = "equalizeed-case-events"
}

resource "google_pubsub_topic" "dead_letter" {
  name = "equalizeed-dead-letter"
}

resource "google_cloud_run_v2_service" "orchestrator" {
  name = "equalizeed-orchestrator"
  location = var.region
  deletion_protection = true
  template {
    service_account = google_service_account.orchestrator.email
    timeout = "600s"
    scaling {
      min_instance_count = 0
      max_instance_count = 20
    }
    containers {
      image = var.orchestrator_image
      resources {
        limits = { cpu = "2", memory = "2Gi" }
      }
      env {
        name = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name = "GOOGLE_CLOUD_LOCATION"
        value = "global"
      }
      env {
        name = "MODEL_ARMOR_LOCATION"
        value = var.region
      }
      env {
        name = "GOOGLE_GENAI_USE_VERTEXAI"
        value = "true"
      }
      env {
        name = "GEMINI_MODEL"
        value = "gemini-3.5-flash"
      }
      env {
        name = "MODEL_ARMOR_TEMPLATE"
        value = "projects/${var.project_id}/locations/${var.region}/templates/equalizeed"
      }
      env {
        name = "ENVIRONMENT"
        value = "production"
      }
      env {
        name = "STATE_BACKEND"
        value = "firestore"
      }
      env {
        name = "FIRESTORE_DATABASE"
        value = google_firestore_database.cases.name
      }
      startup_probe {
        http_get {
          path = "/healthz"
        }
        failure_threshold = 12
        period_seconds = 5
      }
      liveness_probe {
        http_get {
          path = "/healthz"
        }
        period_seconds = 30
      }
    }
  }
  depends_on = [google_project_service.required]
}

resource "google_cloud_run_v2_service_iam_member" "pubsub_invoke" {
  project = var.project_id
  location = google_cloud_run_v2_service.orchestrator.location
  name = google_cloud_run_v2_service.orchestrator.name
  role = "roles/run.invoker"
  member = "serviceAccount:${google_service_account.pubsub_invoker.email}"
}

resource "google_service_account_iam_member" "pubsub_token_creator" {
  service_account_id = google_service_account.pubsub_invoker.name
  role = "roles/iam.serviceAccountTokenCreator"
  member = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_subscription" "case_worker" {
  name = "equalizeed-case-worker"
  topic = google_pubsub_topic.case_events.id
  ack_deadline_seconds = 600
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
  dead_letter_policy {
    dead_letter_topic = google_pubsub_topic.dead_letter.id
    max_delivery_attempts = 5
  }
  push_config {
    push_endpoint = "${google_cloud_run_v2_service.orchestrator.uri}/events/pubsub"
    oidc_token {
      service_account_email = google_service_account.pubsub_invoker.email
    }
  }
}

resource "google_pubsub_topic_iam_member" "dead_letter_publisher" {
  topic = google_pubsub_topic.dead_letter.name
  role = "roles/pubsub.publisher"
  member = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_subscription_iam_member" "dead_letter_subscriber" {
  subscription = google_pubsub_subscription.case_worker.name
  role = "roles/pubsub.subscriber"
  member = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

output "orchestrator_url" {
  value = google_cloud_run_v2_service.orchestrator.uri
}
