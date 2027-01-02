"""Read coverage and attribution checks using real artifact storage."""

import pytest

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.casting import Cast, Correction
from cine_forge.schemas.scene import Scene, SceneIndexEntry
from cine_forge.services.injected_assets import InjectedAssetService
from cine_forge.services.read_book import read_script, recordings
from tests.render_fixtures import _fixture_wav_bytes
from tests.storyboard_fixtures import metadata, save_artifact

pytestmark = pytest.mark.unit


def _scene(store, number, *elements):
    scene = Scene(
        scene_id=f"scene_{number:03}",
        scene_number=number,
        heading="INT. ELEVATOR",
        location="Elevator",
        time_of_day="DAY",
        int_ext="INT",
        tone_mood="tense",
        confidence=1,
        source_span={"start_line": 1, "end_line": 10},
        elements=[dict(element_type=kind, content=text) for kind, text in elements],
    )
    return store.save_artifact("scene", scene.scene_id, scene.model_dump(), metadata("test scene"))


def _timeline(store, first, second):
    entries = [
        dict(
            scene_id=ref.entity_id,
            scene_ref=ref.model_dump(),
            script_position=i,
            edit_position=3 - i,
            story_position=i,
            estimated_duration_seconds=5,
        )
        for i, ref in enumerate([first, second], 1)
    ]
    save_artifact(
        store,
        "timeline",
        "project",
        dict(total_scenes=2, estimated_runtime_seconds=10, entries=entries),
    )


def test_keep_the_airtag_questions_and_require_review_instead_of_reading_action(tmp_path):
    store = ArtifactStore(tmp_path)
    # Mariner scene_004 v2, elements 13–22 in the normal extraction.
    _scene(
        store,
        4,
        ("character", "ROSE"),
        ("dialogue", "How the hell did you find me?"),
        ("dialogue", "Mariner looks down and mumbles something."),
        ("character", "ROSE"),
        ("parenthetical", "(annoyed)"),
        ("dialogue", "What?"),
        ("character", "MARINER"),
        ("dialogue", "AirTag."),
        ("character", "ROSE"),
        ("dialogue", "What??"),
    )
    _, [scene] = read_script(store, Cast())
    assert [(line.speaker, line.text) for line in scene.lines if line.status == "spoken"] == [
        ("ROSE", "How the hell did you find me?"),
        ("ROSE", "What?"),
        ("MARINER", "AirTag."),
        ("ROSE", "What??"),
    ]
    assert scene.lines[2].hint == "(annoyed)"
    assert scene.lines[3].hint == ""
    pending = scene.lines[1]
    assert pending.status == "review"
    cast = Cast(
        corrections={pending.id: Correction(speaker="MARINER", text=pending.text, action=True)}
    )
    _, [updated] = read_script(store, cast)
    assert updated.lines[1].status == "action"
    assert updated.lines[1].original == pending.text
    assert updated.lines[2:] == scene.lines[2:]
    assert read_script(store, Cast())[1][0] == scene


def test_timeline_pins_order_source_and_versioned_corrections(tmp_path):
    store = ArtifactStore(tmp_path)
    first = _scene(store, 2, ("character", "ROSE (O.S.)"), ("dialogue", "  Stop. "))
    second = _scene(store, 7, ("character", "Rose (CONT’D)"), ("dialogue", "Stop."))
    _scene(store, 2, ("character", "ROSE"), ("dialogue", "New text"))
    cast = Cast(corrections={"scene_002:v1:1": Correction(speaker="MARINER", text="Go.")})
    # Without an explicit timeline the latest scene wins and old corrections cannot apply.
    no_timeline, scenes = read_script(store, cast)
    assert no_timeline is None
    assert [s.id for s in scenes] == ["scene_002", "scene_007"]
    assert scenes[0].lines[0].id == "scene_002:v2:1"
    assert scenes[0].lines[0].text == "New text"
    _timeline(store, first, second)
    timeline, [a, b] = read_script(store, cast)
    assert timeline == store.latest_ref("timeline", "project")
    assert [a.ref, b.ref] == [second, first]
    assert a.lines[0].speaker == "ROSE"
    assert b.lines[0].speaker == "MARINER"
    assert b.lines[0].text == "Go."
    assert b.lines[0].original == "  Stop. "
    assert b.lines[0].hint == "(O.S.)"


def test_index_excludes_old_scenes_and_unattributed_text_never_inherits_a_speaker(tmp_path):
    store = ArtifactStore(tmp_path)
    assert read_script(store, Cast()) == (None, [])
    _scene(store, 1, ("character", "ROSE"), ("dialogue", "Old take"))
    current = _scene(
        store,
        5,
        ("dialogue", "No cue"),
        ("character", "X"),
        ("action", "Door opens."),
        ("dialogue", "No cue either"),
    )
    entry = SceneIndexEntry.model_validate(store.load_artifact(current).data)
    save_artifact(
        store,
        "scene_index",
        "project",
        dict(
            total_scenes=1,
            estimated_runtime_minutes=1,
            scenes_passed_qa=1,
            scenes_need_review=0,
            entries=[entry.model_dump()],
        ),
    )
    _, [scene] = read_script(store, Cast())
    assert scene.id == "scene_005"
    assert [(line.speaker, line.status) for line in scene.lines] == [("", "review"), ("", "review")]
    (tmp_path / current.path).unlink()
    with pytest.raises(LookupError, match="missing"):
        read_script(store, Cast())


def test_recordings_use_only_current_local_manifest_files(tmp_path):
    store = ArtifactStore(tmp_path / "project")
    service = InjectedAssetService(store.project_dir)
    _scene(store, 1)
    for label in ("first", "second"):
        manifest = service.inject_asset(
            target_kind="scene",
            target_id="scene_001",
            purpose="dialogue",
            filename=label + ".wav",
            content=_fixture_wav_bytes(),
        )
    first, second = recordings(store)
    assert [first.id, second.id] == [a.asset_id for a in manifest.assets]
    assert (
        first.source
        == second.source
        == store.latest_ref("injected_asset_manifest", "scene__scene_001")
    )
    assert first.duration == 1
    path = store.project_dir / first.media
    outside = tmp_path / "outside.wav"
    path.rename(outside)
    path.symlink_to(outside)
    assert recordings(store) == [second]
    save_artifact(
        store,
        "injected_asset_manifest",
        "scene__scene_001",
        {**manifest.model_dump(mode="json"), "assets": []},
    )
    assert recordings(store) == []
