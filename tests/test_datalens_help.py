from typing import get_args

from datasifter.datalens import AliasRegistry, AttributeConcept, get_help_catalog
from datasifter.datalens.help import format_help_catalog
from datasifter.datalens.intents import (
    ClarifyIntent,
    CreateProposal,
    DeleteProposal,
    MoveProposal,
    ProposedMutationIntent,
    SearchIntent,
    UpdateProposal,
)


def test_catalog_exposes_supported_intents_and_operations():
    catalog = get_help_catalog()
    search_help = next(item for item in catalog.intents if item.intent == "search")
    count_help = next(
        item for item in catalog.directory_information if item.key == "count_people"
    )
    object_count_help = next(
        item for item in catalog.directory_information if item.key == "count_objects"
    )
    create_help = next(
        item
        for item in catalog.intents
        if item.intent == "proposed_mutation" and item.operation == "create"
    )
    update_help = next(
        item
        for item in catalog.intents
        if item.intent == "proposed_mutation" and item.operation == "update"
    )
    standard_help = next(
        item for item in catalog.backends if item.backend.value == "standard_ldap"
    )
    ad_help = next(
        item for item in catalog.backends if item.backend.value == "active_directory"
    )
    intents = {
        get_args(cls.model_fields["intent"].annotation)[0]
        for cls in (SearchIntent, ProposedMutationIntent, ClarifyIntent)
    }
    operations = {
        get_args(cls.model_fields["operation"].annotation)[0]
        for cls in (CreateProposal, UpdateProposal, DeleteProposal, MoveProposal)
    }
    assert {item.intent for item in catalog.intents} == intents
    assert {item.operation for item in catalog.intents if item.intent == "proposed_mutation"} == operations
    assert all(item.example for item in catalog.intents)
    assert "profile's Base DN" in search_help.description
    assert "descendant" in search_help.description
    assert "configured profile Base DN" in count_help.description
    assert "base (the starting object)" in count_help.description
    assert "one (immediate children)" in count_help.description
    assert "sub (the full subtree)" in count_help.description
    assert "Explain Scopes" in count_help.description
    assert "(objectClass=*)" in object_count_help.description
    assert "paged LDAP results" in object_count_help.description
    assert "directory type" in create_help.description
    assert "proxyAddresses, member, description, and objectClass" in update_help.description
    assert "replacing all values" in update_help.description
    assert any("inetOrgPerson" in difference and "uid" in difference
               for difference in standard_help.differences)
    assert any("posixAccount" in difference for difference in standard_help.differences)
    assert any("pwdAccountLockedTime" in difference for difference in standard_help.differences)
    assert any("userPrincipalName" in difference for difference in ad_help.differences)
    assert any("explicit Security or Distribution" in difference
               for difference in ad_help.differences)
    assert any("profile Base DN" in difference for difference in ad_help.differences)
    assert any("pwdLastSet=0" in difference for difference in ad_help.differences)
    assert any("groupOfUniqueNames" in difference
               for difference in standard_help.differences)
    assert any("WILL_NOT_PERFORM" in constraint for constraint in catalog.safety_constraints)
    assert {item.backend.value for item in catalog.backends} == {"standard_ldap", "active_directory"}
    assert catalog.safety_constraints
    assert "Attribute aliases" in format_help_catalog(catalog)
    assert {item.key for item in catalog.directory_information} == {
        "current_target", "count_people", "count_objects", "monitor"
    }
    assert "Directory information (no model required)" in format_help_catalog(catalog)
    assert catalog.model_dump(mode="json")["version"] == 1


def test_catalog_reflects_effective_custom_alias_registry():
    registry = AliasRegistry()
    registry.register(
        AttributeConcept(
            key="site_email", label="site email", phrases=("email", "work inbox"),
            standard_ldap=("mail",), active_directory=("mail",),
        ),
        replace=True,
    )
    catalog = get_help_catalog(registry)
    matches = [concept for concept in catalog.aliases if "email" in concept.phrases]
    assert [concept.key for concept in matches] == ["site_email"]
    assert "work inbox" in format_help_catalog(catalog)
