import math
import random

import pytest

import learn
from learn.quiz import CONFIDENCE, Question


def q(answer="b"):
    return Question(prompt=r"Is $\frac{a}{b}$ {braced}?", options={"a": "no", "b": "yes"}, answer=answer, revisit="m02 §1")


def test_a_question_needs_its_answer_among_the_options():
    with pytest.raises(ValueError):
        q(answer="c")


def test_shuffle_is_fixed_per_question_and_keeps_every_option():
    assert q().shuffled() == q().shuffled()
    assert sorted(q().shuffled()) == ["a", "b"]


def test_latex_braces_survive_the_form_template():
    form = learn.quiz([q()])
    assert form.value is None
    assert "frac" in form.text and "{braced}" in form.text


def test_feedback_waits_for_submission_then_scores_and_scores_confidence():
    assert "Check answers" in learn.feedback([q()], None).text
    right = learn.feedback([q()], {"a0": "b", "c0": "Certain"}).text
    wrong = learn.feedback([q()], {"a0": "a", "c0": "Certain"}).text
    assert "1 / 1" in right and "0.003" in right
    assert "0 / 1" in wrong and "confident miss" in wrong and "Revisit m02 §1" in wrong


def test_reveal_hides_the_result_until_a_prediction_is_locked():
    assert "Lock in" in learn.reveal(q(), None, "SECRET").text
    assert "SECRET" not in learn.reveal(q(), {"a0": None}, "SECRET").text
    assert "SECRET" in learn.reveal(q(), {"a0": "a"}, "SECRET").text


def test_numeric_check_respects_tolerance_and_always_offers_the_solution():
    near = learn.check({"x": 0.68}, answer=0.6818, tolerance=0.005, worked="WORKED").text
    far = learn.check({"x": 0.5}, answer=0.6818, tolerance=0.005, worked="WORKED").text
    assert "Right" in near and "Not quite" in far and "Worked solution" in far


def test_ordering_marks_each_step_against_the_true_order():
    steps = ["one", "two", "three"]
    display = list(steps)
    random.Random("Order").shuffle(display)
    perfect = {f"s{i}": str(steps.index(s) + 1) for i, s in enumerate(display)}
    assert "3 / 3" in learn.check_order("Order", steps, perfect).text
    assert "0 / 3" in learn.check_order("Order", steps, {k: None for k in perfect}).text


def test_confidence_levels_read_as_probabilities():
    assert all(0.5 <= p < 1 for p in CONFIDENCE.values())


def test_source_names_the_repository_file_and_line():
    from open_textbook.otkd.solvers import newton

    text = learn.source(newton.newton).text
    assert "solvers/otkd/src/open_textbook/otkd/solvers/newton.py:" in text
    with pytest.raises(ValueError):
        learn.source()


def test_source_file_shows_a_slice_of_a_repository_file():
    text = learn.source_file("solvers/ot-solve/src/kernels/newton.rs", start=1, end=5).text
    assert "solvers/ot-solve/src/kernels/newton.rs:1-5" in text


def test_spine_pieces_render():
    assert "The question." in learn.question("Why?").text
    text = learn.watch_out("Dividing by h.", "Contrast.", "Halve h.").text
    assert "Watch out." in text and "Check:" in text
    assert "Hint 2" in learn.hint("a", "b").text
    assert "Your connection" in learn.connection("Where?").text
    assert "Answers" in learn.answers({"1": "x"}).text
    text = learn.setting("Find $x$.", ("x", "\\mathbb{R}", "the root")).text
    assert "Problem." in text and "Symbol" in text
    assert "How these symbols connect" not in text
    nested = learn.setting(
        "Find $x$.",
        ("x", "\\mathbb{R}", "the root"),
        connects="The map $f$ sends $x$ to its residual.",
        notes={"$x$ — the unknown": "Any real value where $f(x) = 0$."},
    ).text
    assert "How these symbols connect" in nested
    assert "Symbol-by-symbol notes" in nested
    assert "the unknown" in nested
    with pytest.raises(ValueError):
        learn.setting("Find $x$.")
    with pytest.raises(ValueError):
        learn.setting("Find $x$.", ("|x|", "\\mathbb{R}", "a cell-breaking bar"))
    with pytest.raises(ValueError):
        learn.setting("Find $x$.", ("x", "\\mathbb{R}", "the root"), notes={})
    with pytest.raises(ValueError):
        learn.setting("Find $x$.", ("x", "\\mathbb{R}", "the root"), notes={"$x$": "   "})


def test_breaks_and_derivations_validate():
    with pytest.raises(ValueError):
        learn.Breaks(1, "Newton", " ", "x", "y")
    with pytest.raises(ValueError):
        learn.Derivation("§1 A", "Insecure", "http://example.org", "x")
    with pytest.raises(ValueError):
        learn.derivations([])


def test_corner_finds_every_example_and_reads_every_committed_payload():
    from learn import corner

    for name in (
        "double-wishbone",
        "double-wishbone-two-leg",
        "double-wishbone-ubj",
        "double-wishbone-compliant",
        "ride-height",
        "quarter-car",
        "four-corner-multilink",
        "four-corner-tyre-spring",
    ):
        assert (corner.example(name) / "topology.yaml").is_file()
    for path in sorted(corner.BUNDLE.glob("*/out.js")):
        assert corner.read_payload(path), path
    with pytest.raises(FileNotFoundError):
        corner.example("no-such-model")


def test_wasm_kernel_solves_and_validates_inputs():
    from learn import corner
    from learn.wasm import Kernel

    kin = Kernel(corner.BUNDLE / "four-corner-multilink" / "kernel")
    assert kin.geometry() == 0
    frame = kin.solve({"road-fr": 0.0, "road-fl": 0.0, "road-rr": 0.0, "road-rl": 0.0, "steer": 0.0}, reset=True)
    assert 0.0 <= frame.residual < 1e-10

    with pytest.raises(ValueError, match="no load slots"):
        kin.set_loads([[0.0, 0.0, -3000.0]])
    with pytest.raises(KeyError, match="unknown drive"):
        kin.solve({"not-a-drive": 0.0})
    with pytest.raises(ValueError, match="expects"):
        kin.solve([0.0])

    tyre = Kernel(corner.BUNDLE / "four-corner-tyre-spring" / "kernel")
    assert tyre.geometry() == 0
    tyre.set_loads([[0.0, 0.0, -3000.0]] * 4)
    eq = tyre.solve({"steer": 0.0}, reset=True)
    assert 0.0 <= eq.residual < 1e-8
    drop_mm = 1000.0 * (0.36 - eq.point("wc-fr")[2])
    assert 14.5 < drop_mm < 15.5
    with pytest.raises(ValueError, match="expects"):
        tyre.set_loads([[0.0, 0.0, -3000.0]])


def test_suspension_helpers_and_rear_rocker_geometry():
    import numpy as np
    from learn import corner, suspension
    from learn.wasm import Kernel

    drives = suspension.drive(0.020, 0.030, 0.010, 0.005)
    assert drives["road-fr"] == pytest.approx(0.010)
    assert drives["road-fl"] == pytest.approx(0.040)
    assert drives["road-rr"] == pytest.approx(0.000)
    assert drives["road-rl"] == pytest.approx(0.030)
    assert drives["steer"] == pytest.approx(0.005)

    kin = Kernel(corner.BUNDLE / "four-corner-multilink" / "kernel")
    kin.geometry()
    design = kin.solve(suspension.drive(0.0, 0.0, 0.0, 0.0), reset=True)
    markup = suspension.svg(design.world)
    assert markup.startswith("<svg ") and markup.endswith("</svg>")
    assert "<polygon" in markup and "<polyline" in markup

    # Regression: rear rocker spring arm stays local to the rear pivot (not 3 m forward).
    cam = suspension.camera(np.array(list(design.world.values())), 760, 430, -0.62, 0.42)
    for rear in ("rr", "rl"):
        markup_pr, end = suspension._pushrod(design.world, rear, cam)
        assert end is not None and end[1] < -1.0
        polylines = markup_pr.split('points="')[1:]
        assert len(polylines) == 4
        arm_pts = [tuple(map(float, pair.split(","))) for pair in polylines[2].split('"')[0].split()]
        span = float(np.hypot(arm_pts[1][0] - arm_pts[0][0], arm_pts[1][1] - arm_pts[0][1]))
        assert span < 60.0, f"{rear} rocker spring arm stretched {span:.1f} px"

    # A rigid yaw keeps every camber and turns every toe by the yaw angle.
    still = suspension.measure(design.world, design.world)
    turned = suspension.measure(suspension.yawed(design.world, 0.25), design.world)
    for before, after in zip(still, turned, strict=True):
        assert after["camber"] == pytest.approx(before["camber"], abs=1e-12)
        assert after["toe"] == pytest.approx(math.degrees(0.25), abs=1e-12)

    tyre = Kernel(corner.BUNDLE / "four-corner-tyre-spring" / "kernel")
    tyre.geometry()
    eq, ideal = suspension.spring_frame(tyre, 200.0, 3000.0)
    assert ideal == pytest.approx(-0.015)


def test_figure_bundles_esm_and_wasm_modules_for_marimo():
    import learn
    from learn.figure import render_iframe_html

    for slug, expected_mod in (
        ("nb-m01-epsilon", "assets/figures/kit.js"),
        ("nb-s09-rig", "four-corner-multilink/kernel/kernel.js"),
        ("nb-s09-tyre", "four-corner-tyre-spring/kernel/kernel.js"),
    ):
        doc = render_iframe_html(slug)
        assert '<script type="importmap">' in doc
        assert f'data-figure="{slug}"' in doc
        assert expected_mod in doc
        iframe = learn.figure(slug)
        assert "<iframe" in iframe.text


def test_export_builds_deterministic_study_notes_with_live_figures():
    from learn import export

    md = export.export_notebook(export.TARGETS["m01"])
    assert "kind: study-notes" in md
    assert ":::figure study-notes" in md
    assert ":::figure nb-m01-epsilon" in md
    assert ":::figure nb-m01-order" in md
    assert ":::figure nb-m01-richardson" in md
    assert 'class="nb-why"' in md
    assert md == export.export_notebook(export.TARGETS["m01"])

    s09_md = export.export_notebook(export.TARGETS["s09"])
    assert ":::figure nb-s09-rig" in s09_md
    assert ":::figure nb-s09-tyre" in s09_md
    assert s09_md == export.export_notebook(export.TARGETS["s09"])
