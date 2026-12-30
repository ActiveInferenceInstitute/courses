"""Offline Markdown extraction for speech and text output."""

from src.text_to_speech.utils import extract_text_from_markdown


def test_images_are_removed_before_link_labels_are_extracted():
    """Do not narrate image markup, alt text, or a leftover exclamation mark."""
    source = "![Cycle diagram](fig.png) See [the guide](guide.md). ![](icon.png)"
    assert extract_text_from_markdown(source) == "See the guide."
    assert extract_text_from_markdown("A ![diagram](fig(1).png) B") == "A B"


def test_underscore_emphasis_respects_identifier_boundaries():
    """Preserve identifiers, including ones in links or surrounded by emphasis."""
    source = "Read _this_, __then__ [variational_free_energy](f.md) and `a__b__c`."
    assert (
        extract_text_from_markdown(source) == "Read this, then variational_free_energy and a__b__c."
    )
    assert extract_text_from_markdown("(_prediction_error_)") == "(prediction_error)"
    assert (
        extract_text_from_markdown("Use `__init__` and `_value_`.") == "Use __init__ and _value_."
    )
