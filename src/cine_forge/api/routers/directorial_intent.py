"""Operator-only actions on the immutable decision history."""

import fcntl
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Query

from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.directorial_intent import ChoiceId, ChoiceInput, ChoiceView, Revision
from cine_forge.services.directorial_intent import (
    ChoiceConflict,
    create_choice,
    history,
    list_choices,
    revise,
)


def choice_router(get_store: Callable[[str], ArtifactStore]) -> APIRouter:
    router = APIRouter(prefix="/directorial-intent")

    @contextmanager
    def project(project_id: str) -> Iterator[ArtifactStore]:
        store = get_store(project_id)
        # ArtifactStore's own lock covers only a single instance, not read/compare/append.
        with (store.project_dir / ".director-choices.lock").open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield store
            except ChoiceConflict as exc:
                raise ServiceError("choice_conflict", str(exc), status_code=409) from exc
            except LookupError as exc:
                raise ServiceError("choice_not_found", str(exc), status_code=404) from exc
            except ValueError as exc:
                raise ServiceError("invalid_choice", str(exc), status_code=422) from exc

    @router.get("")
    def choices(
        project_id: str, cut_version: int | None = Query(default=None, gt=0)
    ) -> list[ChoiceView]:
        with project(project_id) as store:
            return list_choices(store, cut_version)

    @router.post("")
    def create(project_id: str, body: ChoiceInput) -> ChoiceView:
        with project(project_id) as store:
            return create_choice(store, body)

    @router.get("/{key}")
    def revisions(project_id: str, key: ChoiceId) -> list[ChoiceView]:
        with project(project_id) as store:
            return history(store, key)

    @router.post("/{key}")
    def update(project_id: str, key: ChoiceId, body: Revision) -> ChoiceView:
        with project(project_id) as store:
            return revise(store, key, body)

    return router
