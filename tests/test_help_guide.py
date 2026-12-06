from PyQt6.QtCore import Qt

from datasifter.ui.help_guide import HELP_SECTIONS, HelpGuideDialog


def test_help_guide_search_filters_and_displays_matching_article(qtbot):
    dialog = HelpGuideDialog()
    qtbot.addWidget(dialog)

    dialog.search_input.setText("WILL_NOT_PERFORM")

    matching_titles = [
        dialog.section_list.item(index).text()
        for index in range(dialog.section_list.count())
    ]
    assert matching_titles == [
        "TLS, certificates, and connection security",
        "Troubleshooting and LDAP errors",
    ]
    dialog.section_list.setCurrentRow(1)
    assert "WILL_NOT_PERFORM" in dialog.content.toPlainText()
    assert dialog.search_status.text() == "2 matching section(s)"


def test_help_guide_sections_support_keyboard_navigation(qtbot):
    dialog = HelpGuideDialog()
    qtbot.addWidget(dialog)
    dialog.section_list.setFocus()

    qtbot.keyClick(dialog.section_list, Qt.Key.Key_Down)

    assert dialog.section_list.currentRow() == 1
    assert dialog.content.toPlainText().startswith("Search scopes, filters, and paging")


def test_help_guide_accessibility_and_required_topics(qtbot):
    dialog = HelpGuideDialog()
    qtbot.addWidget(dialog)

    assert dialog.search_label.buddy() is dialog.search_input
    assert dialog.search_input.accessibleName() == "Search help guide"
    assert dialog.section_list.accessibleName() == "Help guide sections"
    assert dialog.content.accessibleName() == "Help article"
    assert dialog.content.isReadOnly()
    assert len(HELP_SECTIONS) >= 5

    all_content = "\n".join(
        f"{section.title}\n{section.content}" for section in HELP_SECTIONS
    )
    for required_topic in (
        "Wildcards",
        "LDIF IMPORT PREVIEW",
        "MODIFY VERSUS MODIFY DN",
        "Read-Only",
        "objectGUID",
        "INSUFF_ACCESS_RIGHTS",
    ):
        assert required_topic.casefold() in all_content.casefold()
