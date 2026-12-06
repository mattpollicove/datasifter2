import pytest

from datasifter.directory.filters import (
    FilterSyntaxError,
    escape_filter_value,
    schema_context,
    structured_filter,
    validate_filter,
)


@pytest.mark.parametrize(
    "expression",
    [
        "(objectClass=person)",
        "(&(objectClass=person)(uid=jdoe))",
        "(!(uid=*))",
        "(cn=ad*)",
        "(uid>=100)",
        "(cn:caseExactMatch:=Jane)",
        "(:1.2.3.4:=value)",
        r"(cn=Jane\20Doe)",
        r"(cn=escaped\00nul)",
        "(cn=)",
    ],
)
def test_accepts_valid_filter_structures(expression):
    validate_filter(expression)


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "objectClass=person",
        "(&(objectClass=person))tail",
        "(&(objectClass=person)",
        "(&)",
        "(:dn:=value)",
        "(!(uid=*)(cn=Jane))",
        "(invalid attr=value)",
        r"(cn=bad\z0)",
        "(cn=raw\x00nul)",
        "(cn>=a*b)",
        "(cn~=a*b)",
    ],
)
def test_rejects_invalid_filter_structures(expression):
    with pytest.raises(FilterSyntaxError):
        validate_filter(expression)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("*", r"\2a"),
        ("(", r"\28"),
        (")", r"\29"),
        ("\\", r"\5c"),
        ("\x00", r"\00"),
        ("a*()\\\x00z", r"a\2a\28\29\5c\00z"),
    ],
)
def test_escape_filter_value_escapes_rfc4515_specials(value, expected):
    assert escape_filter_value(value) == expected


def test_schema_context_contains_only_structural_metadata():
    context = schema_context(["person", "top"], ["cn", "uid"])

    assert "person" in context
    assert "uid" in context
    assert "Jane Doe" not in context


@pytest.mark.parametrize(
    ("request_text", "expected"),
    [
        ("show all entries with lastname starting with the letter b", "(sn=b*)"),
        ("Find all people who have a last name starting with s", "(sn=s*)"),
        ("last name starts with B", "(sn=B*)"),
        ("surname beginning with letter b", "(sn=b*)"),
        ("sn begins with the letters Mc", "(sn=Mc*)"),
        ("first name that starts with the letter J", "(givenName=J*)"),
        ("sn ending with the letters son", "(sn=*son)"),
        ("sn ends in the letter b.", "(sn=*b)"),
        ("sn start with b", "(sn=b*)"),
        ("sn begin with b", "(sn=b*)"),
        ("cn contains the word Smith", "(cn=*Smith*)"),
        ("telephone number containing the digits 732", "(telephoneNumber=*732*)"),
        ('cn contains "Jane Doe"', "(cn=*Jane Doe*)"),
        ("cn contains 'Jane Doe'", "(cn=*Jane Doe*)"),
        ('cn contains "Research and Development"', "(cn=*Research and Development*)"),
        ('cn contains "phone"', "(cn=*phone*)"),
        ('cn contains "a*(b)\\\\c"', r"(cn=*a\2a\28b\29\5c\5cc*)"),
        ('cn contains "staff in ou Sales"', "(cn=*staff in ou Sales*)"),
        ("sn or givenName starts with the letter b", "(|(sn=b*)(givenName=b*))"),
        ("sn starts with b in ou People", "(sn=b*)"),
        ("Show entries whose LAST NAME is starting with the letter B!", "(sn=B*)"),
        ("sn starts with the letter \u00c9", "(sn=\u00c9*)"),
        ('cn contains "staff in ou Sales" in ou People', "(cn=*staff in ou Sales*)"),
        ("cn contains phone", "(cn=*phone*)"),
        ("sn with cn", "(sn=*cn*)"),
    ],
)
def test_search_phrasing_preserves_the_complete_value(request_text, expected):
    attributes = ["sn", "givenName", "cn", "telephoneNumber"]

    result = structured_filter(request_text, attributes)

    assert result == expected
    validate_filter(result)


@pytest.mark.parametrize(
    ("request_text", "attributes", "expected"),
    [
        (
            "show user mattp",
            [
                "objectClass",
                "cn",
                "uid",
                "sAMAccountName",
                "userPrincipalName",
                "displayName",
                "mail",
                "employeeNumber",
            ],
            (
                "(&(objectClass=person)(|(cn=mattp)(uid=mattp)(sAMAccountName=mattp)"
                "(userPrincipalName=mattp)(displayName=mattp)(mail=mattp)(employeeNumber=mattp)))"
            ),
        ),
        (
            'find user "Matt Pollicove"',
            ["objectClass", "cn", "uid"],
            "(&(objectClass=person)(|(cn=Matt Pollicove)(uid=Matt Pollicove)))",
        ),
        (
            "show user 'Matt Pollicove'",
            ["objectClass", "cn", "uid"],
            "(&(objectClass=person)(|(cn=Matt Pollicove)(uid=Matt Pollicove)))",
        ),
        (
            'show user "matt*(p)"',
            ["objectClass", "cn", "uid"],
            r"(&(objectClass=person)(|(cn=matt\2a\28p\29)(uid=matt\2a\28p\29)))",
        ),
        (
            'show user "a*(b)\\c\x00"',
            ["objectClass", "cn", "uid"],
            (
                r"(&(objectClass=person)(|(cn=a\2a\28b\29\5cc\00)"
                r"(uid=a\2a\28b\29\5cc\00)))"
            ),
        ),
    ],
)
def test_user_lookup_checks_schema_supported_identity_attributes(
    request_text, attributes, expected
):
    result = structured_filter(request_text, attributes)

    assert result == expected
    validate_filter(result)


@pytest.mark.parametrize(
    "request_text",
    [
        "sn starts with b extra condition",
        "sn starts with b or c",
        "sn starts with b and mail contains example",
        "sn does not start with b",
        "sn starts with the letter",
        "sn starts with",
        'cn contains "Jane Doe',
        'cn contains "Jane Doe" extra condition',
        "unknownAttribute starts with b",
        "sn or unknownAttribute starts with b",
        "sn starts with b in ou People with mail example",
        "sn with b extra condition",
        "sn or unknownAttribute with b",
        'cn contains ""',
    ],
)
def test_ambiguous_search_phrasing_falls_back_to_the_model(request_text):
    assert structured_filter(request_text, ["sn", "cn", "mail"]) is None


def test_relevant_schema_keeps_core_and_request_matches():
    from datasifter.directory.filters import relevant_schema

    classes, attributes = relevant_schema(
        "show entries with phone number including 732 in ou people",
        ["inetOrgPerson", "ds-cfg-backend", "person"],
        ["cn", "telephoneNumber", "homePhone", "mobile", "ds-cfg-unrelated", "uid"],
    )
    assert classes == ["person", "inetOrgPerson"]
    assert attributes[:3] == ["cn", "uid", "telephoneNumber"]
    assert {"homePhone", "mobile"} <= set(attributes)
    assert "ds-cfg-unrelated" not in attributes
