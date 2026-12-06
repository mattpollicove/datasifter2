"""Searchable, keyboard-navigable help for directory workflows."""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True, slots=True)
class HelpSection:
    title: str
    content: str


HELP_SECTIONS = (
    HelpSection(
        "Core CRUD workflows",
        """CONNECT AND READ
Connect to a directory profile, select a Base DN, enter an LDAP filter in the Directory
Workbench, choose a scope, and click Search. Select a result to inspect its attributes.
The Show operational attributes option requests additional server-maintained attributes.
        Use Directory > Export search results to save the fetched result set as CSV, JSON, or LDIF;
        the export uses fetched attributes, including operational attributes when requested. A selected
        entry can also be exported as LDIF.

CREATE USERS, GROUPS, OUS, AND OTHER OBJECTS
Select Add entry and choose the object classes and parent location offered by the directory
schema. Standard LDAP users default to inetOrgPerson and require cn, sn, and uid. POSIX account
classes are optional and can add schema-specific required attributes. Active Directory users
require cn, sAMAccountName, userPrincipalName, and an existing OU/container or the profile
Base DN. Active Directory group creation also requires a Security/Distribution category and
Global/Domain Local/Universal scope. OUs and generic objects must meet their selected classes'
schema requirements.

UPDATE SINGLE- AND MULTI-VALUED ATTRIBUTES
Edit a value in the selected-entry attribute table and choose Save attribute changes. Values
in a cell are line-separated. Saving an existing attribute replaces its complete value set;
preserve every value you want to keep. Clearing a value removes the attribute. Add attribute
adds a new schema-known attribute. In Data Lens mutation requests, multi-valued attributes such
as member, proxyAddresses, description, and objectClass distinguish Add value, Remove specific
value, and Replace all values. Name the intended operation explicitly; review it before applying.

LDIF IMPORT PREVIEW
Choose Directory > Import LDIF change records. DataSifter validates the whole file before
showing a confirmation list with each record's change type, target DN, and affected attributes.
This is a change-record preview, not a server-read before/after value comparison. Apply submits
records in file order. LDAP imports are not atomic: earlier records or sub-operations may have
been applied if a later record fails.

MOVE OR RENAME
Select an entry and choose Rename / move. Enter the new relative DN and, if moving, the new
parent DN; review the target and the delete-old-RDN choice before confirmation. This uses LDAP
Modify DN. It changes the entry's name/location, not arbitrary attributes.

DELETE
Select an entry and choose Delete entry. Deletion prompts by default. A non-empty container
cannot be deleted as a leaf; remove children first or explicitly choose recursive deletion after
reviewing the impact. Do not ask again suppresses delete prompts for the current session;
Settings > Application settings > Reset Confirmation Prompts restores them. A read-only profile
blocks every write, including these operations.""",
    ),
    HelpSection(
        "Search scopes, filters, and paging",
        """BASE DN
Searches default to the active profile's Base DN. You can accept it or enter a narrower Base DN
for one operation; the override must be the saved Base DN or one of its descendants and does
not modify the profile.

SCOPES
base: only the starting object. Example: inspect cn=Ada,ou=People,dc=example,dc=com.
one: immediate children only, not the starting object. Example: list entries directly under
     ou=People,dc=example,dc=com.
sub: the starting object and all descendants. Example: search everywhere under ou=People.
The same scope choices apply to searches and counts. Use Explain Scopes beside the selector for
the in-app definitions.

FILTERS AND WILDCARDS
LDAP filters use RFC 4515 syntax. Examples:
  (cn=j*)
  (sAMAccountName=smith*)
  (&(objectClass=user)(cn=j*))
An unescaped asterisk in a raw filter is an intentional wildcard. To search for a literal
special character in an assertion value, use its RFC 4515 hex escape: * is \\2a, ( is \\28,
) is \\29, backslash is \\5c, and NUL is \\00. Structured search values are escaped by the
application; malformed raw filter syntax is rejected before connecting.

PAGING AND COUNTS
Search and count requests use LDAP paged results so large directories can exceed a server's
single-page limit (including Active Directory's common 1,000-entry default). Search results
load in pages; use the Workbench's paging controls to fetch more. Counts continue through
available pages automatically. Counts include only entries visible to the bound account;
directory permissions can hide objects.""",
    ),
    HelpSection(
        "TLS, certificates, and connection security",
        """TRANSPORT
Plain LDAP (commonly port 389) does not encrypt directory traffic. StartTLS upgrades LDAP on
port 389; LDAPS uses implicit TLS (commonly port 636). Use StartTLS or LDAPS for production
connections and whenever sending confidential information.

PASSWORD OPERATIONS
Password changes/resets are the writes DataSifter enforces as requiring encryption. Password
dialog operations and modifications of userPassword or unicodePwd (including LDIF changes) are
blocked over Plain LDAP before the write is sent. Active Directory may otherwise return
WILL_NOT_PERFORM. Ordinary attribute writes are not all automatically blocked on Plain LDAP;
follow your organization's transport policy for sensitive directory data. On a selected entry,
use Change password; an Active Directory administrator reset can optionally require a change
at next logon. Standard LDAP has no universal equivalent.

CERTIFICATE AND CLIENT AUTHENTICATION OPTIONS
Profiles can verify the system trust chain and server name, use a custom CA certificate, or
approve a self-signed/untrusted chain through the warned trust-on-first-use fingerprint flow.
The approved SHA-256 fingerprint is checked on later connections to detect certificate
rotation. Optional client certificate/private-key authentication is available; SASL EXTERNAL
requires StartTLS or LDAPS. Keep private keys and passphrases protected.

READ-ONLY AND REFERRALS
Read-Only Mode is a profile setting enforced by the shared directory service; create, modify,
delete, move/rename, password, and LDIF writes are blocked, not merely hidden. LDAP referral
chasing is off by default and can be enabled per profile. Enable it only when the referred
directory is trusted and reachable under your organization's policy.""",
    ),
    HelpSection(
        "Active Directory and Standard LDAP",
        """USER CREATION
Active Directory requires cn, sAMAccountName, userPrincipalName, and an existing target OU or
container (or the profile Base DN). Standard LDAP defaults to inetOrgPerson and requires cn,
sn, and uid. posixAccount is optional; the server schema determines any extra required values.

GROUPS AND MEMBERSHIP
Active Directory groups require a category (Security or Distribution) and scope (Global,
Domain Local, or Universal); DataSifter derives groupType from those choices. Standard LDAP
group classes vary by server. Common membership attributes are member for groupOfNames,
uniqueMember for groupOfUniqueNames, and memberUid for posixGroup. The schema controls which
classes and attributes are valid.

ACCOUNT STATE
Active Directory enable/disable changes the disabled bit in userAccountControl while preserving
other flags; unlock sets lockoutTime to 0. Standard LDAP uses whichever supported schema
attribute is available, such as nsAccountLock, ds-pwp-account-disabled, loginDisabled, or
pwdAccountLockedTime. There is no single account-state attribute shared by every LDAP server.
Active Directory's force-change-at-next-logon option uses pwdLastSet=0.

SYSTEM AND BINARY ATTRIBUTES
distinguishedName, objectGUID, and objectSid are read-only in the Workbench. objectGUID and
objectSid display as UUID/SID text when conversion succeeds. Other binary values are masked
with a byte-count placeholder. Operational/system attributes are not generally writable;
the server schema and access controls remain authoritative.""",
    ),
    HelpSection(
        "Troubleshooting and LDAP errors",
        """NOT_ALLOWED_ON_NON_LEAF
A delete targeted a container with child entries. Delete the children first, or deliberately
select recursive deletion and review that it removes the whole subtree.

WILL_NOT_PERFORM
Active Directory commonly returns this for a password operation over plaintext LDAP. Configure
the profile for LDAPS or StartTLS, confirm the certificate is trusted, then retry only after
checking whether the first attempt changed the password.

CONSTRAINT_VIOLATION
A value may violate directory policy, syntax, length, uniqueness, or password requirements.
Check the attribute's schema and the server's diagnostic text.

INSUFF_ACCESS_RIGHTS
The bound account lacks permission for the target object or attribute. Check directory ACLs,
the target OU, and whether the profile uses the intended account.

OBJECT_CLASS_VIOLATION
The entry's objectClass set or required attributes do not satisfy the server schema. Check the
selected classes and include their required attributes before retrying.

MODIFY VERSUS MODIFY DN
LDAP Modify changes attribute values on an entry. Modify DN (modrdn/moddn) renames its RDN or
moves it to another parent. A move/rename belongs in the Rename / move workflow, not an
attribute edit.

READ THE DIAGNOSTIC
For unhandled LDAP/AD failures, DataSifter shows the raw result code and diagnostic message.
Use the target DN, result code, and server diagnostic when checking server logs or requesting
administrator help. If a connection was lost or an audit/final confirmation failed after a
write, verify directory state before retrying; LDAP writes are not transactional across batches.""",
    ),
)


class HelpGuideDialog(QDialog):
    """Searchable help articles with keyboard-operable section navigation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("DataSifter Help Guide")
        self.resize(960, 680)
        self.setMinimumSize(720, 480)

        layout = QVBoxLayout(self)
        search_row = QHBoxLayout()
        self.search_label = QLabel("&Search help:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter sections by words or phrases")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setAccessibleName("Search help guide")
        self.search_input.setAccessibleDescription(
            "Filters the section list by text found in section titles and articles."
        )
        self.search_label.setBuddy(self.search_input)
        search_row.addWidget(self.search_label)
        search_row.addWidget(self.search_input, 1)
        layout.addLayout(search_row)

        splitter = QSplitter()
        self.section_list = QListWidget()
        self.section_list.setAccessibleName("Help guide sections")
        self.section_list.setAccessibleDescription(
            "Use the arrow keys to navigate help sections."
        )
        self.content = QPlainTextEdit()
        self.content.setReadOnly(True)
        self.content.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.content.setAccessibleName("Help article")
        self.content.setAccessibleDescription("Read-only help content for the selected section.")
        splitter.addWidget(self.section_list)
        splitter.addWidget(self.content)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([250, 710])
        layout.addWidget(splitter, 1)

        self.search_status = QLabel()
        self.search_status.setAccessibleName("Help search results")
        layout.addWidget(self.search_status)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._visible_sections: list[HelpSection] = []
        self.search_input.textChanged.connect(self._filter_sections)
        self.section_list.currentRowChanged.connect(self._show_section)
        self._filter_sections("")

    def _filter_sections(self, query: str) -> None:
        terms = query.casefold().split()
        matches = [
            section
            for section in HELP_SECTIONS
            if all(
                term in f"{section.title}\n{section.content}".casefold()
                for term in terms
            )
        ]
        self._visible_sections = matches
        self.section_list.blockSignals(True)
        self.section_list.clear()
        for section in matches:
            self.section_list.addItem(section.title)
        self.section_list.blockSignals(False)
        count = len(matches)
        if terms:
            self.search_status.setText(f"{count} matching section(s)")
        else:
            self.search_status.setText(f"{count} help section(s)")
        if matches:
            self.section_list.setCurrentRow(0)
            self._show_section(0)
        else:
            self.content.setPlainText("No help sections match this search.")

    def _show_section(self, row: int) -> None:
        if row < 0 or row >= len(self._visible_sections):
            return
        section = self._visible_sections[row]
        self.content.setPlainText(f"{section.title}\n\n{section.content}")
        terms = self.search_input.text().split()
        if terms:
            self.content.find(terms[0])
