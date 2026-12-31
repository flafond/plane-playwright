from collections.abc import Mapping
from typing import Any

import requests


def fetch_version(base_url: str) -> str:
    """Return the running Plane version. This endpoint needs no credentials."""
    response = requests.get(f'{base_url.rstrip("/")}/api/instances/', timeout=5)
    response.raise_for_status()
    return str(response.json()['instance']['current_version'])


class PlaneAPI:
    def __init__(self, base_url: str, api_key: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "X-API-Key": api_key,
            }
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self.session.request(method, f"{self.base_url}{path}", timeout=30, **kwargs)
        if not response.ok:
            raise RuntimeError(f"{method} {path} failed ({response.status_code}: {response.text})")
        if response.status_code == 204:
            return None
        return response.json()

    def create_project(self, workspace_slug: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/workspaces/{workspace_slug}/projects/", json=payload)

    def get_project(self, workspace_slug: str, project_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/")

    def delete_project(self, workspace_slug: str, project_id: str) -> None:
        self._request("DELETE", f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/")

    def create_label(
        self, workspace_slug: str, project_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/labels/",
            json=payload,
        )

    def create_module(
        self, workspace_slug: str, project_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/modules/",
            json=payload,
        )

    def create_work_item(
        self, workspace_slug: str, project_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/work-items/",
            json=payload,
        )

    def add_project_member(
        self, workspace_slug: str, project_id: str, member_id: str
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/members/",
            json={"member": member_id, "role": 15},
        )

    def get_work_item(
        self, workspace_slug: str, project_id: str, work_item_id: str
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/work-items/{work_item_id}/",
        )

    def list_module_work_items(
        self, workspace_slug: str, project_id: str, module_id: str
    ) -> list[dict[str, Any]]:
        response = self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/"
            f"modules/{module_id}/module-issues/",
        )
        return response["results"] if isinstance(response, dict) else response

    def list_cycle_work_items(
        self, workspace_slug: str, project_id: str, cycle_id: str
    ) -> list[dict[str, Any]]:
        response = self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/"
            f"cycles/{cycle_id}/cycle-issues/",
        )
        return response["results"] if isinstance(response, dict) else response

    def list_work_items(self, workspace_slug: str, project_id: str) -> list[dict[str, Any]]:
        response = self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/work-items/",
        )
        return response["results"] if isinstance(response, dict) else response

    def create_cycle(
        self, workspace_slug: str, project_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/cycles/",
            json=payload,
        )

    def get_cycle(self, workspace_slug: str, project_id: str, cycle_id: str) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/cycles/{cycle_id}/",
        )

    def add_cycle_work_items(
        self, workspace_slug: str, project_id: str, cycle_id: str, work_item_ids: list[str]
    ) -> None:
        self._request(
            'POST',
            f'/api/v1/workspaces/{workspace_slug}/projects/{project_id}/'
            f'cycles/{cycle_id}/cycle-issues/',
            json={'issues': work_item_ids},
        )

    def list_states(self, workspace_slug: str, project_id: str) -> list[dict[str, Any]]:
        response = self._request(
            'GET', f'/api/v1/workspaces/{workspace_slug}/projects/{project_id}/states/'
        )
        return response['results'] if isinstance(response, dict) else response

    def list_work_item_comments(
        self, workspace_slug: str, project_id: str, work_item_id: str
    ) -> list[dict[str, Any]]:
        response = self._request(
            'GET',
            f'/api/v1/workspaces/{workspace_slug}/projects/{project_id}/'
            f'work-items/{work_item_id}/comments/',
        )
        return response['results'] if isinstance(response, dict) else response

    def create_view(
        self, workspace_slug: str, project_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/views/",
            json=payload,
        )

    def get_view(self, workspace_slug: str, project_id: str, view_id: str) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/workspaces/{workspace_slug}/projects/{project_id}/views/{view_id}/",
        )

    def list_members(self, workspace_slug: str) -> list[dict[str, Any]]:
        response = self._request("GET", f"/api/v1/workspaces/{workspace_slug}/members/")
        return response["results"] if isinstance(response, dict) else response
