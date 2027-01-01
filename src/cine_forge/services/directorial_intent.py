"""Project operator decisions, independent of renderers and taste learning."""

import re
from uuid import uuid4

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.directorial_intent import ChoiceInput, ChoiceView, Direction, Revision
from cine_forge.schemas.models import ArtifactMetadata, ArtifactRef
from cine_forge.schemas.suggestion import Decision
from cine_forge.services.decision_evidence import Cut, capture, load_cut, resolve


class ChoiceConflict(Exception):
    """The requested change conflicts with the current head or protection."""


def _read(store: ArtifactStore, ref: ArtifactRef) -> Decision:
    decision = Decision.model_validate(store.load_artifact(ref).data)
    if not decision.direction or decision.decision_id != ref.entity_id:
        raise LookupError("Unknown director choice.")
    return decision


def _view(store: ArtifactStore, ref: ArtifactRef, target: Cut | None) -> ChoiceView:
    record = _read(store, ref)
    detail = record.direction
    assert detail is not None
    moment = detail.choice.moment
    evidence = detail.evidence
    current = (
        resolve(moment, evidence, target, store=store, decision=ref)
        if moment and evidence
        else None
    )
    return ChoiceView(
        id=record.decision_id,
        version=ref.version,
        choice=detail.choice,
        locked=detail.locked,
        active=detail.active,
        action=detail.action,
        branch_of=detail.branch_of.entity_id if detail.branch_of else None,
        media=evidence.media if evidence else None,
        resolved=current,
        status="project" if not moment else "matched" if current else "unresolved",
        speaker=record.decided_by,
        created_at=record.created_at.isoformat(),
    )


def _overlap(a: ChoiceView, b: ChoiceView) -> bool:
    if a.id == b.id or not (a.active and b.active):
        return False
    if a.choice.subject.casefold() != b.choice.subject.casefold():
        return False
    if "unresolved" in (a.status, b.status):
        return False
    if a.resolved and b.resolved:
        return a.resolved.start < b.resolved.end and b.resolved.start < a.resolved.end
    return True


def list_choices(store: ArtifactStore, cut_version: int | None = None) -> list[ChoiceView]:
    target = load_cut(store, cut_version)
    rows = [
        _view(store, ref, target)
        for key in store.list_entities("decision")
        if re.fullmatch(r"direction-[a-f0-9]{32}", key)
        and (ref := store.latest_ref("decision", key))
    ]
    rows.sort(key=lambda row: row.created_at, reverse=True)
    for row in rows:
        row.overlaps = [item.id for item in rows if _overlap(row, item)]
    return rows


def _versions(store: ArtifactStore, key: str) -> list[ArtifactRef]:
    if not re.fullmatch(r"direction-[a-f0-9]{32}", key):
        raise LookupError("Unknown director choice.")
    refs = store.list_versions("decision", key)
    if not refs:
        raise LookupError("Unknown director choice.")
    return refs


def history(store: ArtifactStore, key: str) -> list[ChoiceView]:
    target = load_cut(store, None)
    return [_view(store, ref, target) for ref in reversed(_versions(store, key))]


def _save(store: ArtifactStore, detail: Direction, parents: list[ArtifactRef]) -> ChoiceView:
    choice = detail.choice
    new = detail.action in ("create", "branch")
    key = f"direction-{uuid4().hex}" if new else parents[0].entity_id
    assert key
    targets = [detail.evidence.cut] if detail.evidence else []
    moment = choice.moment
    scope = f"cut v{moment.cut_version}, {moment.start:g}–{moment.end:g}s" if moment else "project"
    protection = ", locked" if detail.locked else ""
    record = Decision(
        decision_id=key,
        decided_by="human",
        summary=f"{choice.subject} [{choice.strength}{protection}, {scope}] {choice.intent}",
        rationale=choice.reason,
        alternatives_considered=choice.alternatives,
        affected_artifacts=targets,
        direction=detail,
    )
    ref = store.save_artifact(
        artifact_type="decision",
        entity_id=key,
        data=record.model_dump(mode="json"),
        metadata=ArtifactMetadata(
            lineage=parents + targets,
            intent=detail.action,
            rationale=choice.reason,
            confidence=1.0,
            source="human",
            producing_module="directorial_intent",
        ),
    )
    return _view(store, ref, load_cut(store, None))


def create_choice(store: ArtifactStore, choice: ChoiceInput) -> ChoiceView:
    return _save(store, Direction(choice=choice, evidence=capture(store, choice.moment)), [])


def revise(store: ArtifactStore, key: str, request: Revision) -> ChoiceView:
    versions = _versions(store, key)
    head = versions[-1]
    if head.version != request.expected_version:
        raise ChoiceConflict("This choice changed. Refresh before revising it.")
    detail = _read(store, head).direction
    assert detail
    action = request.action
    parents = [head]
    if detail.locked and action not in ("unlock", "branch"):
        raise ChoiceConflict("Explicitly unlock this choice first.")
    if action == "edit":
        assert request.choice
        if request.choice.moment != detail.choice.moment:
            detail.evidence = capture(store, request.choice.moment)
        detail.choice = request.choice
    elif action == "restore":
        old = next((r for r in versions[:-1] if r.version == request.restore_version), None)
        if not old:
            raise LookupError("Unknown earlier revision.")
        previous = _read(store, old).direction
        assert previous
        detail.choice, detail.evidence = previous.choice, previous.evidence
        parents.append(old)
    elif action == "branch":
        detail.active = detail.locked = False
        detail.branch_of = head
    elif action == "deactivate":
        if not detail.active:
            raise ChoiceConflict("Already inactive.")
        detail.active = False
    elif action == "activate":
        if detail.active:
            raise ChoiceConflict("This choice is already active.")
        detail.active = True
    else:
        if not detail.active or detail.locked == (action == "lock"):
            raise ChoiceConflict("That lock change is unavailable.")
        detail.locked = action == "lock"
    detail.action = action
    return _save(store, detail, parents)
