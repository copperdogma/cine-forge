"""Project-local script and recording inventory for casting and directed reads."""

import re
from pathlib import Path

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.casting import Cast, ReadLine, ReadScene, Recording
from cine_forge.schemas.injected_asset import InjectedAssetManifest
from cine_forge.schemas.models import ArtifactRef
from cine_forge.schemas.scene import Scene, SceneIndex
from cine_forge.schemas.timeline import Timeline
from cine_forge.services.injected_assets import manifest_entity_id

# Delivery qualifiers used by screenplay ingest belong to the direction, not the role.
_QUALIFIERS = re.compile(
    r"(?:\s*\((?:V\.?O\.?|O\.?S\.?|O\.?C\.?|CONT['’]?D|CONTINUED|OFF|ON RADIO)\))+$",
    re.IGNORECASE,
)


def _dialogue(scene: Scene, ref: ArtifactRef, cast: Cast) -> list[ReadLine]:
    speaker = qualifier = ""
    hints: list[str] = []
    lines = []
    fresh_cue = False
    for index, element in enumerate(scene.elements):
        text = element.content.strip()
        if element.element_type == "character":
            name = _QUALIFIERS.sub("", text).strip()
            speaker = " ".join(name.upper().split())
            qualifier = text[len(name) :].strip()
            fresh_cue = bool(speaker)
            hints.clear()
        elif element.element_type == "parenthetical":
            hints.append(text)
        elif element.element_type == "dialogue":
            key = f"{scene.scene_id}:v{ref.version}:{index}"
            line = ReadLine(
                id=key,
                scene=ref,
                index=index,
                speaker=speaker,
                original=element.content,
                text=element.content,
                hint=" ".join(filter(None, [qualifier, *hints])),
                status="spoken" if fresh_cue and text else "review",
            )
            if override := cast.corrections.get(key):
                line.speaker = override.speaker
                line.text = override.text
                line.status = "action" if override.action else "spoken"
            lines.append(line)
            # One cue can precede dialogue, action mislabelled as dialogue, or
            # a continuation. Keep ambiguous rows for the director to decide.
            fresh_cue = False
            hints.clear()
        else:
            speaker = qualifier = ""
            fresh_cue = False
            hints.clear()
    return lines


def _project_file(store: ArtifactStore, relative: str) -> bool:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or "\\" in relative:
        return False
    full = (store.project_dir / path).resolve()
    return full.is_relative_to(store.project_dir.resolve()) and full.is_file()


def _load_scene(store: ArtifactStore, ref: ArtifactRef) -> Scene:
    if (
        ref.artifact_type != "scene"
        or not _project_file(store, ref.path)
        or ref not in store.list_versions("scene", ref.entity_id)
    ):
        raise LookupError("A scene referenced by the script is unavailable.")
    scene = Scene.model_validate(store.load_artifact(ref).data)
    if scene.scene_id != ref.entity_id:
        raise ValueError("The scene identity does not match its source.")
    return scene


def _order(store: ArtifactStore) -> tuple[ArtifactRef | None, list[ArtifactRef]]:
    timeline = store.latest_ref("timeline", "project")
    if timeline:
        data = Timeline.model_validate(store.load_artifact(timeline).data)
        if any(entry.scene_id != entry.scene_ref.entity_id for entry in data.entries):
            raise ValueError("A timeline entry refers to a different scene.")
        return timeline, [e.scene_ref for e in sorted(data.entries, key=lambda e: e.edit_position)]

    # Early casting works before timeline generation. Prefer the index, which
    # excludes obsolete scene artifacts left on disk after a script revision.
    index = store.latest_ref("scene_index", "project")
    if index:
        entries = SceneIndex.model_validate(store.load_artifact(index).data).entries
        ids = [e.scene_id for e in sorted(entries, key=lambda e: e.scene_number)]
    else:
        ids = sorted(store.list_entities("scene"))
    refs = []
    for scene_id in ids:
        if not scene_id or Path(scene_id).name != scene_id or scene_id in {".", ".."}:
            raise ValueError("Invalid scene identifier.")
        ref = store.latest_ref("scene", scene_id)
        if ref:
            refs.append(ref)
        elif index:
            raise LookupError(f"Scene {scene_id} is missing from the project.")
    if not index:
        refs.sort(key=lambda ref: _load_scene(store, ref).scene_number)
    return None, refs


def read_script(store: ArtifactStore, cast: Cast) -> tuple[ArtifactRef | None, list[ReadScene]]:
    timeline, refs = _order(store)
    scenes = []
    for ref in refs:
        scene = _load_scene(store, ref)
        scenes.append(
            ReadScene(
                id=scene.scene_id, heading=scene.heading, ref=ref, lines=_dialogue(scene, ref, cast)
            )
        )
    return timeline, scenes


def recordings(store: ArtifactStore) -> list[Recording]:
    """Expose usable audio files from the current manifests only."""
    kind = "injected_asset_manifest"
    rows = []
    for key in sorted(store.list_entities(kind)):
        if not key.startswith(("project__", "scene__", "character__")):
            continue
        ref = store.latest_ref(kind, key)
        if not ref or not _project_file(store, ref.path):
            continue
        manifest = InjectedAssetManifest.model_validate(store.load_artifact(ref).data)
        if key != manifest_entity_id(manifest.target_kind, manifest.target_id):
            raise ValueError("Recording manifest has an inconsistent target.")
        for asset in manifest.assets:
            if asset.asset_type != "audio" or not _project_file(store, asset.file_path):
                continue
            rows.append(
                Recording(
                    id=asset.asset_id,
                    label=f"{manifest.display_name} · {asset.filename}",
                    media=asset.file_path,
                    source=ref,
                    duration=asset.duration_seconds,
                )
            )
    return rows
