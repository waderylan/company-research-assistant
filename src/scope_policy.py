"""Product-wide scope messages and identity handling for web-only research."""
import re

SCOPE_HELP = (
    "I cover public-company filings, financial comparisons, risks and current developments. "
    "Indexed filings cover NVIDIA, AMD, Intel and Qualcomm. "
    "Try: Explain Intel's FY2025 competition; compare AMD's FY2024 and FY2025 revenue; "
    "summarize Qualcomm's customer risks; or find recent NVIDIA announcements. "
    "For another public company, name it and a date window for a web-only update. "
    "Each request is self-contained; include the company and period."
)
SELF_CONTAINED = "Each request is self-contained. Please specify the company, period, task or calculation, and any assumptions needed from the prior turn."
WEB_LABEL = "This is a web-only update, not filing-grounded; this company's filings are not indexed."


def greeting(question):
    """Only a whole greeting uses the local welcome; substantive clauses still plan."""
    return bool(re.fullmatch(r"\s*(?:hi|hello|hey|good (?:morning|afternoon|evening))(?: there)?[!.\s]*", question, re.I))


def company_pattern(company):
    from src.request_routing import COMPANY_ALIASES
    return COMPANY_ALIASES.get(company, (company, re.escape(company)))[1]


def company_name(company):
    from src.source_collection import COMPANIES
    return COMPANIES.get(company, (None, company))[1]
