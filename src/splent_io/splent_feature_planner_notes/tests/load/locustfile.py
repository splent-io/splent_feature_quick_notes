from locust import HttpUser, TaskSet, task
from splent_framework.environment.host import get_host_for_locust_testing


class SplentFeaturePlannerNotesBehavior(TaskSet):
    def on_start(self):
        self.index()

    @task
    def index(self):
        response = self.client.get("/notas/")

        if response.status_code != 200:
            print(f"SplentFeaturePlannerNotes index failed: {response.status_code}")


class SplentFeaturePlannerNotesUser(HttpUser):
    tasks = [SplentFeaturePlannerNotesBehavior]
    min_wait = 5000
    max_wait = 9000
    host = get_host_for_locust_testing()
