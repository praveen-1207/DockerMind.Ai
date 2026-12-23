import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.api.routes import build as build_routes
from backend.app.core import config
from backend.app.main import app
from backend.app.services import docker_build_service


class BuildGateTests(unittest.TestCase):
    def test_demo_builds_are_disabled_by_default(self):
        with (
            patch.object(docker_build_service, "DEMO_MODE", True),
            patch.object(docker_build_service, "DEMO_BUILDS_ENABLED", False),
            patch.object(
                docker_build_service,
                "ISOLATED_BUILD_ENVIRONMENT_READY",
                False,
            ),
            patch.object(
                docker_build_service,
                "is_demo_build_kill_switch_active",
                return_value=False,
            ),
        ):
            reason = docker_build_service.get_build_rejection_reason()
        self.assertEqual(reason, "Docker builds are disabled in demo mode.")

    def test_actual_docker_builds_remain_blocked_until_isolation_exists(self):
        with (
            patch.object(docker_build_service, "DEMO_MODE", False),
            patch.object(
                docker_build_service,
                "ISOLATED_BUILD_ENVIRONMENT_READY",
                False,
            ),
            patch.object(
                docker_build_service,
                "is_demo_build_kill_switch_active",
                return_value=False,
            ),
        ):
            reason = docker_build_service.get_build_rejection_reason(
                simulate_build=False
            )
        self.assertEqual(
            reason,
            "Actual Docker builds are disabled until build isolation is verified.",
        )

    def test_emergency_kill_switch_blocks_at_service_boundary(self):
        with (
            patch.object(
                docker_build_service,
                "is_demo_build_kill_switch_active",
                return_value=True,
            ),
            patch.object(docker_build_service.asyncio, "create_task") as create_task,
        ):
            with self.assertRaises(docker_build_service.BuildDisabledError):
                docker_build_service.start_docker_build("test-session")
        create_task.assert_not_called()

    def test_sentinel_file_toggles_kill_switch_without_restart(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            sentinel = Path(temp_dir) / ".disable-builds"
            with patch.object(config, "DEMO_BUILD_KILL_SWITCH_FILE", sentinel):
                self.assertFalse(config.is_demo_build_kill_switch_active())
                sentinel.touch()
                self.assertTrue(config.is_demo_build_kill_switch_active())

    def test_route_rejects_build_before_starting_service(self):
        client = TestClient(app, base_url="http://127.0.0.1")
        with (
            patch.object(
                build_routes,
                "get_build_rejection_reason",
                return_value="Builds are disabled by the emergency kill switch.",
            ),
            patch.object(build_routes, "start_docker_build") as start_build,
        ):
            response = client.post(
                "/api/docker/build",
                json={
                    "session_id": "test-session",
                    "image_tag": "demo:latest",
                    "simulate_build": False,
                },
            )
        self.assertEqual(response.status_code, 503)
        start_build.assert_not_called()

    def test_route_blocks_actual_build_by_default(self):
        client = TestClient(app, base_url="http://127.0.0.1")
        with (
            patch.object(docker_build_service, "DEMO_MODE", False),
            patch.object(docker_build_service, "DEMO_BUILDS_ENABLED", False),
            patch.object(
                docker_build_service,
                "ISOLATED_BUILD_ENVIRONMENT_READY",
                False,
            ),
            patch.object(
                docker_build_service,
                "is_demo_build_kill_switch_active",
                return_value=False,
            ),
            patch.object(build_routes, "start_docker_build") as start_build,
        ):
            response = client.post(
                "/api/docker/build",
                json={
                    "session_id": "test-session",
                    "image_tag": "demo:latest",
                    "simulate_build": False,
                },
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("isolation is verified", response.json()["detail"])
        start_build.assert_not_called()

    def test_worker_boundary_honors_kill_switch_without_checking_docker(self):
        build_id = "build-test"
        docker_build_service.BUILD_SESSIONS[build_id] = {
            "build_id": build_id,
            "session_id": "test-session",
            "status": "building",
            "start_time": 0.0,
            "duration_seconds": 0.0,
            "log_lines": [],
        }
        try:
            with (
                patch.object(
                    docker_build_service,
                    "is_demo_build_kill_switch_active",
                    return_value=True,
                ),
                patch.object(
                    docker_build_service,
                    "is_docker_available",
                ) as docker_available,
            ):
                asyncio.run(
                    docker_build_service._run_build_worker(
                        build_id,
                        "test-session",
                        Path(tempfile.gettempdir()),
                        "demo:latest",
                        False,
                    )
                )
            self.assertEqual(
                docker_build_service.BUILD_SESSIONS[build_id]["status"],
                "failed",
            )
            self.assertIn(
                "emergency kill switch",
                docker_build_service.BUILD_SESSIONS[build_id]["error_message"],
            )
            docker_available.assert_not_called()
        finally:
            docker_build_service.BUILD_SESSIONS.pop(build_id, None)

    def test_static_simulation_remains_available_outside_demo_mode(self):
        with (
            patch.object(docker_build_service, "DEMO_MODE", False),
            patch.object(docker_build_service, "DEMO_BUILDS_ENABLED", False),
            patch.object(
                docker_build_service,
                "ISOLATED_BUILD_ENVIRONMENT_READY",
                False,
            ),
            patch.object(
                docker_build_service,
                "is_demo_build_kill_switch_active",
                return_value=False,
            ),
        ):
            reason = docker_build_service.get_build_rejection_reason(
                simulate_build=True
            )
        self.assertIsNone(reason)


if __name__ == "__main__":
    unittest.main()
