"""Operator-only cut review endpoints. No model tools can publish a take."""

import fcntl
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Query

from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.models import ArtifactRef
from cine_forge.schemas.render_revision import (
    Candidate,
    Generate,
    Restore,
    Review,
    Reviewed,
    RevisionContext,
    RevisionPlan,
    RevisionRequest,
    Trial,
    TrialId,
)
from cine_forge.services import render_revision, revision_plan
from cine_forge.services.directorial_intent import ChoiceConflict


@contextmanager
def _checked(store: ArtifactStore, *, publish: bool = False) -> Iterator[ArtifactStore]:
    try:
        # Coordinate read/compare/publish with both other accepts and notebook edits.
        # Never hold this across a provider request.
        if publish:
            with (store.project_dir / ".director-choices.lock").open("a") as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                yield store
        else:
            yield store
    except ChoiceConflict as exc:
        raise ServiceError("revision_conflict", str(exc), status_code=409) from exc
    except LookupError as exc:
        raise ServiceError("revision_unavailable", str(exc), status_code=404) from exc
    except ValueError as exc:
        raise ServiceError("invalid_revision", str(exc), status_code=422) from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise ServiceError(
            "revision_media",
            "Could not process this media. Check the source take.",
            status_code=422,
        ) from exc


def revision_router(get_store: Callable[[str], ArtifactStore]) -> APIRouter:
    router = APIRouter(prefix="/render-revisions")

    @router.get("")
    def context(project_id: str, cut_version: int = Query(gt=0)) -> RevisionContext:
        with _checked(get_store(project_id)) as store:
            return revision_plan.context(store, cut_version)

    @router.get("/trials")
    def trials(project_id: str, cut_version: int = Query(gt=0)) -> list[Trial]:
        with _checked(get_store(project_id)) as store:
            return render_revision.trials(store, cut_version)

    @router.post("/plan")
    def plan(project_id: str, body: RevisionRequest) -> RevisionPlan:
        with _checked(get_store(project_id)) as store:
            return revision_plan.plan(store, body)

    @router.post("/generate")
    def generate(project_id: str, body: Generate) -> Candidate:
        with _checked(get_store(project_id)) as store:
            return render_revision.generate(store, body)

    @router.post("/trials/{key}/review")
    def review(project_id: str, key: TrialId, body: Review) -> Reviewed:
        with _checked(get_store(project_id), publish=True) as store:
            return render_revision.review(store, key, body)

    @router.post("/restore")
    def restore(project_id: str, body: Restore) -> ArtifactRef:
        with _checked(get_store(project_id), publish=True) as store:
            return render_revision.restore(store, body)

    return router
