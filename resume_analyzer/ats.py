import re

from .models import (
    ATSIssue,
    ATSReport,
    ContactInfo,
    ParsedResume,
    ResumePage,
    TextBlock,
)

_REQUIRED_SECTIONS = ("summary", "experience", "education", "skills")

_SECTION_ALIASES = {
    "summary": {
        "summary",
        "professional summary",
        "executive summary",
        "career summary",
        "profile",
        "professional profile",
        "objective",
        "career objective",
        "professional objective",
    },
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "relevant experience",
        "employment",
        "employment history",
        "work history",
        "career history",
    },
    "education": {
        "education",
        "academic background",
        "academics",
        "educational background",
        "education and training",
    },
    "skills": {
        "skills",
        "technical skills",
        "key skills",
        "core skills",
        "core competencies",
        "competencies",
        "skills and abilities",
        "technical proficiencies",
        "proficiencies",
    },
    "certifications": {
        "certifications",
        "certification",
        "certificates",
        "licenses and certifications",
        "licenses",
    },
    "projects": {
        "projects",
        "selected projects",
        "personal projects",
        "professional projects",
    },
    "awards": {
        "awards",
        "honors",
        "honours",
        "awards and honors",
        "awards and honours",
    },
    "languages": {
        "languages",
        "language skills",
    },
}

_ALIAS_TO_SECTION = {
    alias: section
    for section, aliases in _SECTION_ALIASES.items()
    for alias in aliases
}

_EMAIL_RE = re.compile(r"(?<![\w.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?1[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)
_LINKEDIN_RE = re.compile(
    r"(?i)(?:https?://)?(?:www\.)?linkedin\.com/(?:in|pub)/[A-Za-z0-9_%-]+/?"
)
_MOJIBAKE_RE = re.compile(r"Ã[^\s]|Â|â€[^\s]?|ï¼|\ufffd|[\x00-\x08\x0b\x0c\x0e-\x1f]")
_MERGED_PUNCTUATION_RE = re.compile(
    r"\b[A-Za-z]{2,}[.!?][A-Z][A-Za-z]*\b"
)
_CAMEL_CASE_RE = re.compile(
    r"\b(?=[A-Za-z]{8,}\b)[A-Za-z]*[a-z][A-Z][A-Za-z]*\b"
)

_NON_NAME_WORDS = {
    "accomplishments",
    "address",
    "administrator",
    "analyst",
    "assistant",
    "awards",
    "business",
    "career",
    "certifications",
    "city",
    "college",
    "company",
    "contact",
    "consultant",
    "coordinator",
    "corporation",
    "curriculum",
    "customer",
    "cv",
    "data",
    "designer",
    "developer",
    "director",
    "education",
    "email",
    "employment",
    "engineer",
    "experience",
    "highlights",
    "history",
    "human",
    "inc",
    "information",
    "interests",
    "it",
    "junior",
    "languages",
    "lead",
    "linkedin",
    "llc",
    "ltd",
    "manager",
    "marketing",
    "name",
    "network",
    "objective",
    "operations",
    "phone",
    "product",
    "professional",
    "profile",
    "program",
    "project",
    "projects",
    "references",
    "resume",
    "resources",
    "sales",
    "school",
    "senior",
    "service",
    "services",
    "skills",
    "software",
    "solutions",
    "specialist",
    "state",
    "summary",
    "support",
    "systems",
    "technical",
    "technician",
    "technology",
    "united",
    "university",
    "vitae",
    "work",
}

_CAMEL_CASE_ALLOWLIST = {
    "autocad",
    "datadomain",
    "devops",
    "github",
    "javascript",
    "linkedin",
    "macos",
    "mcafee",
    "miamibiz",
    "mysql",
    "paypal",
    "postgresql",
    "powerpoint",
    "powershell",
    "powervault",
    "quickbooks",
    "salesforce",
    "sharepoint",
    "solarwinds",
    "solidworks",
    "storsimple",
    "typescript",
    "wordpress",
    "youtube",
}

_PUNCTUATION_ALLOWLIST = {
    "asp.net",
    "vb.net",
}

_DENSE_BLOCK_CHARS = 1500
_DENSE_BLOCK_LINES = 30
_MIN_TEXT_CHARS = 200
_MAX_RECOMMENDED_PAGES = 2


class ATSAnalyzer:
    def analyze(self, resume: ParsedResume) -> ATSReport:
        text = resume.text
        contacts = _extract_contacts(resume, text)
        sections_found = _detect_sections(resume)
        missing_sections = [
            section
            for section in _REQUIRED_SECTIONS
            if section not in sections_found
        ]
        encoding_artifacts = _find_encoding_artifacts(text)
        merged_words = _find_merged_words(text)

        issues: list[ATSIssue] = []
        issues.extend(_contact_issues(contacts))
        issues.extend(_section_issues(missing_sections))
        issues.extend(_readability_issues(resume, encoding_artifacts, merged_words))
        issues.extend(_layout_issues(resume))

        return ATSReport(
            filename=resume.filename,
            contacts=contacts,
            sections_found=sections_found,
            missing_sections=missing_sections,
            merged_words=merged_words,
            encoding_artifacts=encoding_artifacts,
            issues=issues,
        )


def analyze_resume(resume: ParsedResume) -> ATSReport:
    return ATSAnalyzer().analyze(resume)


def _extract_contacts(resume: ParsedResume, text: str) -> ContactInfo:
    email_match = _EMAIL_RE.search(text)
    phone_match = _find_phone(text)
    linkedin_match = _LINKEDIN_RE.search(text)

    return ContactInfo(
        name=_find_name(resume),
        email=email_match.group(1) if email_match else None,
        phone=phone_match,
        linkedin=linkedin_match.group(0) if linkedin_match else None,
    )


def _find_phone(text: str) -> str | None:
    for match in _PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if len(digits) == 10 or (len(digits) == 11 and digits.startswith("1")):
            return candidate
    return None


def _find_name(resume: ParsedResume) -> str | None:
    if not resume.pages:
        return None

    lines: list[str] = []
    for block in resume.pages[0].blocks:
        lines.extend(
            line.strip()
            for line in block.text.splitlines()
            if line.strip()
        )
        if len(lines) >= 10:
            break

    for line in lines[:10]:
        if _normalize_heading(line) in _ALIAS_TO_SECTION:
            break
        if _looks_like_name(line):
            return line

    return None


def _looks_like_name(line: str) -> bool:
    if len(line) < 2 or len(line) > 60:
        return False
    if any(character.isdigit() for character in line):
        return False
    if "@" in line or "http" in line.lower() or "linkedin" in line.lower():
        return False

    normalized = _normalize_heading(line)
    if normalized in _ALIAS_TO_SECTION:
        return False

    tokens = line.split()
    if not 2 <= len(tokens) <= 5:
        return False

    if not all(
        token[0].isupper() and re.fullmatch(r"[A-Za-z][A-Za-z.'-]*", token)
        for token in tokens
    ):
        return False

    lowered = [token.lower().strip(".'-") for token in tokens]
    if any(token in _NON_NAME_WORDS for token in lowered):
        return False

    return True


def _normalize_heading(line: str) -> str:
    cleaned = line.strip().strip("•*-–—: ").strip()
    return re.sub(r"\s+", " ", cleaned).lower()


def _detect_sections(resume: ParsedResume) -> list[str]:
    found: set[str] = set()

    for block in resume.blocks:
        for line in block.text.splitlines():
            normalized = _normalize_heading(line)
            section = _ALIAS_TO_SECTION.get(normalized)
            if section is not None:
                found.add(section)

    return [
        section
        for section in _SECTION_ALIASES
        if section in found
    ]


def _find_encoding_artifacts(text: str) -> list[str]:
    matches = _MOJIBAKE_RE.findall(text)
    return list(dict.fromkeys(matches))


def _find_merged_words(text: str) -> list[str]:
    matches: list[str] = []

    for match in _MERGED_PUNCTUATION_RE.finditer(text):
        token = match.group(0)
        if token.lower() not in _PUNCTUATION_ALLOWLIST:
            matches.append(token)

    for match in _CAMEL_CASE_RE.finditer(text):
        token = match.group(0)
        if token.lower() not in _CAMEL_CASE_ALLOWLIST:
            matches.append(token)

    return list(dict.fromkeys(matches))


def _contact_issues(contacts: ContactInfo) -> list[ATSIssue]:
    issues: list[ATSIssue] = []

    if not contacts.name:
        issues.append(
            ATSIssue(
                code="missing_name",
                category="contact",
                severity="warning",
                message="No candidate name was detected near the top of the resume.",
                recommendation="Place the candidate's full name clearly at the top of page 1.",
            )
        )

    if not contacts.email:
        issues.append(
            ATSIssue(
                code="missing_email",
                category="contact",
                severity="error",
                message="No email address was detected.",
                recommendation="Add a plain-text email address in the contact header.",
            )
        )

    if not contacts.phone:
        issues.append(
            ATSIssue(
                code="missing_phone",
                category="contact",
                severity="error",
                message="No phone number was detected.",
                recommendation="Add a plain-text phone number in the contact header.",
            )
        )

    return issues


def _section_issues(missing_sections: list[str]) -> list[ATSIssue]:
    issues: list[ATSIssue] = []

    for section in missing_sections:
        issues.append(
            ATSIssue(
                code="missing_section",
                category="missing_info",
                severity="warning",
                message=f"Core section missing: {section}.",
                recommendation=(
                    f"Add a clearly labeled {section.title()} section using a standard heading."
                ),
                evidence=section,
            )
        )

    return issues


def _readability_issues(
    resume: ParsedResume,
    encoding_artifacts: list[str],
    merged_words: list[str],
) -> list[ATSIssue]:
    issues: list[ATSIssue] = []
    text_chars = len(resume.text.strip())

    if text_chars < _MIN_TEXT_CHARS:
        issues.append(
            ATSIssue(
                code="low_text_content",
                category="readability",
                severity="error",
                message=(
                    f"Only {text_chars} extractable text characters were found; "
                    "the resume may be incomplete or image-based."
                ),
                recommendation=(
                    "Use a text-based PDF export with selectable text rather than "
                    "a scan or flattened image."
                ),
            )
        )

    if encoding_artifacts:
        samples = ", ".join(repr(item) for item in encoding_artifacts[:5])
        issues.append(
            ATSIssue(
                code="encoding_artifacts",
                category="readability",
                severity="warning",
                message=f"Mojibake or encoding artifacts detected: {samples}.",
                recommendation=(
                    "Re-export the resume with standard UTF-8 fonts and replace "
                    "corrupted dashes/separators with plain text."
                ),
                evidence=samples,
            )
        )

    if merged_words:
        samples = ", ".join(merged_words[:5])
        issues.append(
            ATSIssue(
                code="suspicious_merged_words",
                category="readability",
                severity="warning",
                message=f"Suspicious merged or unspaced words detected: {samples}.",
                recommendation=(
                    "Check for missing spaces or line breaks around punctuation and "
                    "compound words so ATS keyword matching can split them correctly."
                ),
                evidence=samples,
            )
        )

    for page in resume.pages:
        for block in page.blocks:
            line_count = len(
                [line for line in block.text.splitlines() if line.strip()]
            )
            if (
                len(block.text) >= _DENSE_BLOCK_CHARS
                or line_count >= _DENSE_BLOCK_LINES
            ):
                issues.append(
                    ATSIssue(
                        code="dense_text_block",
                        category="readability",
                        severity="warning",
                        message=(
                            f"Page {page.number} block {block.reading_order} is a dense "
                            f"text block ({len(block.text)} chars, {line_count} lines)."
                        ),
                        recommendation=(
                            "Split long blocks into concise bullets and clearly "
                            "separated sections."
                        ),
                        page=page.number,
                        evidence=block.text[:80],
                    )
                )

    return issues


def _layout_issues(resume: ParsedResume) -> list[ATSIssue]:
    issues: list[ATSIssue] = []

    if resume.page_count > _MAX_RECOMMENDED_PAGES:
        issues.append(
            ATSIssue(
                code="excessive_page_count",
                category="layout",
                severity="warning",
                message=(
                    f"Resume has {resume.page_count} pages; "
                    f"{_MAX_RECOMMENDED_PAGES} or fewer is recommended."
                ),
                recommendation="Condense content to a concise one- or two-page resume.",
            )
        )

    for page in resume.pages:
        issues.extend(_page_diagnostic_issues(page))

        if _appears_multi_column(page.blocks):
            issues.append(
                ATSIssue(
                    code="multi_column_layout",
                    category="layout",
                    severity="warning",
                    message=(
                        f"Page {page.number} contains side-by-side text blocks that "
                        "indicate a multi-column layout."
                    ),
                    recommendation=(
                        "Use a single-column layout or verify that ATS extraction "
                        "preserves the intended reading order."
                    ),
                    page=page.number,
                )
            )

    return issues


def _page_diagnostic_issues(page: ResumePage) -> list[ATSIssue]:
    issues: list[ATSIssue] = []

    for diagnostic in page.diagnostics.issues:
        if diagnostic == "empty_page":
            code = "empty_page"
            severity = "error"
            message = f"Page {page.number} has no extractable text."
            recommendation = "Remove blank pages or add selectable text content."
        elif diagnostic == "image_only_page":
            code = "image_only_page"
            severity = "error"
            message = (
                f"Page {page.number} contains images but no extractable text, "
                "suggesting a scanned or flattened page."
            )
            recommendation = "Export a text-based PDF instead of an image-only page."
        elif diagnostic == "text_block_out_of_bounds":
            code = "text_block_out_of_bounds"
            severity = "warning"
            message = f"Page {page.number} has text blocks extending outside the page bounds."
            recommendation = "Check margins, text boxes, and layout overflow before export."
        else:
            code = diagnostic
            severity = "warning"
            message = f"Page {page.number} reported parser diagnostic: {diagnostic}."
            recommendation = "Review page layout and PDF export settings."

        issues.append(
            ATSIssue(
                code=code,
                category="layout",
                severity=severity,
                message=message,
                recommendation=recommendation,
                page=page.number,
                evidence=diagnostic,
            )
        )

    return issues


def _appears_multi_column(blocks: list[TextBlock]) -> bool:
    for index, first in enumerate(blocks):
        for second in blocks[index + 1:]:
            min_height = min(first.height, second.height)
            if min_height < 24:
                continue

            vertical_overlap = min(first.y1, second.y1) - max(first.y0, second.y0)
            if vertical_overlap < min_height * 0.5:
                continue

            left, right = (
                (first, second)
                if first.x0 <= second.x0
                else (second, first)
            )
            if right.x0 - left.x1 >= 20:
                return True

    return False
