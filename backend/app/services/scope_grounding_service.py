"""Semantic-friendly lexical grounding and high-risk claim guards for AI scope drafts."""

from __future__ import annotations

import re

from app.schemas.requirement import Requirement

_WORD = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)?", re.I)
_INTERNAL_ID_TOKEN = re.compile(r"^(?:requirement|missing|deliverable|conflict|question|req)-[a-z0-9-]+$", re.I)

# Ordinary function, connector, and neutral scoping prose words that never introduce scope claims.
_SCAFFOLDING_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what", "which", "would",
    "could", "should", "will", "can", "are", "was", "were", "into", "your", "our",
    "their", "there", "these", "those", "when", "where", "while", "before", "after",
    "until", "unless", "whether", "about", "through", "across", "during", "within",
    "without", "between", "under", "over", "based", "related", "regarding", "around",
    "to", "be", "of", "in", "on", "a", "an", "is", "it", "as", "or", "by", "at",
    "not", "no", "also", "both", "each", "all", "any", "per", "via", "only", "more",
    "client", "project", "scope", "requirement", "requirements", "confirmed", "unclear",
    "missing", "supported", "source", "grounded", "pending", "review", "needed", "needs",
    "need", "must", "have", "has", "may", "state", "stated", "provided", "requested",
    "include", "included", "including", "provide", "providing", "offer", "offering",
    "create", "creating", "build", "building", "develop", "developing", "implement",
    "implementing", "deliver", "delivering", "deliverable", "deliverables", "enable",
    "enabling", "allow", "allowing", "support", "supporting", "ensure", "ensuring",
    "help", "let", "lets", "make", "use", "using", "handle", "handling", "process",
    "processing", "configure", "configured", "configuration", "setup", "set", "up",
    "confirm", "confirmation", "clarify", "clarification", "specify", "specified",
    "define", "definition", "detail", "details", "expect", "expected", "expectation",
    "expectations", "intend", "intended", "prefer", "preferred", "choose", "chosen",
    "select", "selected", "selection", "option", "options", "unknown", "unresolved",
    "undecided", "available", "agree", "agreed", "module", "feature", "features",
    "capability", "capabilities", "functionality", "function", "component", "system",
    "platform", "application", "app", "website", "site", "web", "solution", "tool",
    "workflow", "flow", "experience", "interface", "screen", "view", "page", "pages",
    "portal", "console", "panel", "section", "overview", "objective", "objectives",
    "goal", "goals", "summary", "question", "questions", "criteria", "target", "mode",
    "information", "item", "items", "type", "types", "area", "areas", "level",
    "method", "methods", "approach", "rule", "rules", "policy", "policies", "plan",
    "ready", "work", "working", "well", "better", "clear", "clearly", "exact", "exactly",
}

# Lightweight scoping concept groups allow ordinary paraphrasing without external embeddings.
_CONCEPT_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"status", "state", "progress", "track", "tracking", "monitor", "monitoring", "visibility"}),
    frozenset({"see", "view", "display", "show", "read", "inspect", "check", "browse", "browsing", "lookup"}),
    frozenset({"order", "orders", "purchase", "purchases", "booking", "bookings", "checkout"}),
    frozenset({"customer", "customers", "client", "clients", "buyer", "buyers", "shopper", "shoppers", "user", "users", "member", "members", "visitor", "visitors", "guest", "guests"}),
    frozenset({"admin", "administrator", "administrators", "staff", "manager", "managers", "operator", "operators", "moderator", "moderators", "dashboard"}),
    frozenset({"product", "products", "item", "items", "catalog", "catalogue", "merchandise", "listing", "listings", "inventory", "stock"}),
    frozenset({"cart", "basket", "bag"}),
    frozenset({"pay", "payment", "payments", "checkout", "billing", "transaction", "transactions", "gateway", "provider", "processor"}),
    frozenset({"login", "log", "sign", "signed", "signin", "signup", "register", "registration", "account", "accounts", "auth", "authentication", "authenticate", "authenticated", "authenticat", "credential", "credentials", "identity", "access", "authorize", "authorization", "authorized"}),
    frozenset({"mobile", "phone", "smartphone", "handset", "tablet", "device", "devices", "responsive", "viewport", "breakpoints", "breakpoint"}),
    frozenset({"fast", "quick", "quickly", "speed", "performance", "responsive", "latency", "load", "loading", "throughput"}),
    frozenset({"secure", "security", "safe", "safety", "protect", "protection", "privacy", "private", "confidential", "permission", "permissions", "restricted", "public"}),
    frozenset({"manage", "management", "edit", "editing", "update", "updating", "modify", "maintain", "control", "administer", "administration"}),
    frozenset({"search", "find", "lookup", "filter", "filtering", "sort", "sorting", "query"}),
    frozenset({"upload", "import", "attach", "submit", "ingest", "file", "files", "document", "documents", "image", "images", "media", "photo", "photos"}),
    frozenset({"download", "export", "report", "reports", "reporting", "output", "summary"}),
    frozenset({"notify", "notification", "notifications", "alert", "alerts", "reminder", "reminders", "message", "messages"}),
    frozenset({"model", "models", "ai", "ml", "machine", "learning", "predict", "prediction", "predictions", "classify", "classification", "forecast", "forecasting", "score", "scoring", "train", "training", "dataset", "datasets", "data"}),
    frozenset({"deadline", "date", "dates", "timeline", "schedule", "timeframe", "launch", "delivery", "deliver", "milestone", "milestones", "completion", "finish"}),
    frozenset({"budget", "cost", "pricing", "price", "estimate", "spend", "funding", "financial"}),
    frozenset({"offline", "sync", "synchronization", "syncing", "cached", "cache"}),
    frozenset({"clinic", "appointment", "appointments", "patient", "patients", "schedule", "scheduling"}),
    frozenset({"store", "storefront", "shop", "ecommerce", "e-commerce", "online", "commerce", "retail"}),
    frozenset({"integrate", "integration", "integrations", "connect", "connecting", "connector", "third-party", "external", "api", "apis"}),
)

_HIGH_RISK_VENDORS = (
    "stripe", "paypal", "square", "razorpay", "adyen", "braintree", "authorize.net", "klarna",
    "aws", "amazon web services", "azure", "gcp", "google cloud", "firebase", "supabase",
    "vercel", "render", "heroku", "netlify", "twilio", "sendgrid", "mailgun", "salesforce",
    "hubspot", "shopify", "slack", "zapier", "auth0", "okta", "clerk", "cognito", "algolia",
    "cloudflare", "datadog", "sentry", "openai", "anthropic",
)
_HIGH_RISK_TECH = (
    "react", "angular", "vue", "svelte", "next.js", "nextjs", "nuxt", "typescript", "javascript",
    "python", "java", "kotlin", "swift", "flutter", "react native", "django", "flask", "fastapi",
    "express", "spring", "rails", "laravel", "postgresql", "postgres", "mysql", "sqlite",
    "mongodb", "redis", "elasticsearch", "dynamodb", "graphql", "grpc", "docker", "kubernetes",
    "terraform", "kafka", "rabbitmq", "pytorch", "tensorflow", "scikit-learn", "langchain",
)
_HIGH_RISK_COMPLIANCE_SECURITY = (
    "hipaa", "gdpr", "pci", "pci-dss", "soc2", "soc 2", "iso 27001", "ferpa", "ccpa", "sox",
    "oauth", "oauth2", "oidc", "saml", "sso", "single sign-on", "2fa", "mfa", "two-factor",
    "aes", "aes-256", "tls", "ssl", "encryption", "encrypted", "penetration test", "biometric", "jwt",
)
_HIGH_RISK_METRICS_GUARANTEES = (
    "sla", "uptime", "availability", "sub-second", "zero downtime", "zero-downtime", "24/7",
    "guarantee", "guaranteed", "concurrent users", "requests per second", "transactions per second",
    "rps", "tps", "rmse", "mae", "auc", "roc",
)
_HIGH_RISK_FEATURES = (
    "gps", "geolocation", "bluetooth", "nfc", "barcode", "qr code", "camera", "microphone",
    "push notification", "sms", "whatsapp", "chatbot", "video call", "streaming", "offline mode",
    "dark mode", "multilingual", "multi-language", "crm", "erp", "webhook", "wishlist",
    "subscription", "recurring billing", "loyalty", "fraud detection", "rbac", "role-based",
)

_NUMBER_TOKEN = re.compile(r"\b\d+(?:[.,:/-]\d+)*(?:%|k|m|ms|s)?\b", re.I)
_CURRENCY_PATTERN = re.compile(
    r"(?:[$₹€£¥]|\b(?:usd|inr|eur|gbp|dollars?|rupees?|euros?|pounds?|price|pricing|fee|fees)\b)",
    re.I,
)
_MONTH_OR_DAY_PATTERN = re.compile(
    r"\b(?:january|february|march|april|june|july|august|september|october|november|december|"
    r"jan|feb|apr|aug|sep|sept|oct|nov|dec|monday|tuesday|wednesday|thursday|friday|saturday|sunday|q[1-4])\b|"
    r"\b(?:by|in|before|after|on)\s+may\b",
    re.I,
)
_SPELLED_DURATION = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|thirty|sixty)\s+"
    r"(?:days?|weeks?|months?|years?|hours?|minutes?|seconds?|ms|milliseconds?)\b",
    re.I,
)
_ABSOLUTE_COMMITMENT = re.compile(r"\b(?:guaranteed|always\s+available|100%|never\s+fail)\b", re.I)


def find_unsupported_high_risk_claim(
    text: str,
    trusted_requirements: list[Requirement],
    *,
    original_text: str = "",
) -> str | None:
    """Return a high-risk category name if text introduces ungrounded vendors, tech, prices, dates, or claims."""
    trusted_source = " ".join(
        [
            original_text,
            *[
                f"{item.title} {item.description} {item.evidence_quote or ''}"
                for item in trusted_requirements
            ],
        ]
    ).casefold()
    candidate = text.casefold()

    for token in _NUMBER_TOKEN.findall(candidate):
        if not re.search(rf"(?<!\w){re.escape(token)}(?!\w)", trusted_source):
            return "number_or_quantity"

    if _CURRENCY_PATTERN.search(candidate) and not _CURRENCY_PATTERN.search(trusted_source):
        return "currency_or_price"

    for pattern, label in (
        (_MONTH_OR_DAY_PATTERN, "date_or_deadline"),
        (_SPELLED_DURATION, "date_or_deadline"),
        (_ABSOLUTE_COMMITMENT, "performance_guarantee"),
    ):
        for match in pattern.finditer(candidate):
            phrase = match.group(0).strip()
            if not re.search(rf"\b{re.escape(phrase)}\b", trusted_source):
                return label

    for term_group, label in (
        (_HIGH_RISK_VENDORS, "vendor_or_provider"),
        (_HIGH_RISK_TECH, "technology_or_framework"),
        (_HIGH_RISK_COMPLIANCE_SECURITY, "security_or_compliance"),
        (_HIGH_RISK_METRICS_GUARANTEES, "metric_or_guarantee"),
        (_HIGH_RISK_FEATURES, "new_feature_or_integration"),
    ):
        for term in term_group:
            if _contains_term(candidate, term) and not _contains_term(trusted_source, term):
                return label

    return None


def text_is_grounded(
    text: str,
    selected_requirements: list[Requirement],
    *,
    trusted_pool: list[Requirement] | None = None,
    original_text: str = "",
) -> bool:
    """Accept grounded paraphrases and synonyms while blocking ungrounded features or high-risk claims."""
    if not text or not text.strip():
        return False

    scope_requirements = trusted_pool if trusted_pool is not None else selected_requirements
    if find_unsupported_high_risk_claim(text, scope_requirements, original_text=original_text) is not None:
        return False

    selected_words = _extract_words(
        " ".join(f"{item.title} {item.description} {item.evidence_quote or ''}" for item in selected_requirements)
    )
    pool_words = _extract_words(
        " ".join(f"{item.title} {item.description} {item.evidence_quote or ''}" for item in scope_requirements)
    )
    selected_stems = {_stem(word) for word in selected_words}
    pool_stems = {_stem(word) for word in pool_words}
    selected_concepts = _concepts_for_words(selected_words)
    pool_concepts = _concepts_for_words(pool_words)

    candidate_words = _extract_words(text)
    if not candidate_words:
        return False

    has_selected_anchor = False
    for word in candidate_words:
        if word in _SCAFFOLDING_WORDS:
            continue
        stem = _stem(word)
        word_concepts = _concepts_for_words({word})
        if word in selected_words or stem in selected_stems or bool(word_concepts & selected_concepts):
            has_selected_anchor = True
            continue
        if word in pool_words or stem in pool_stems or bool(word_concepts & pool_concepts):
            continue
        return False

    return has_selected_anchor


def shares_topic_with_requirement(text: str, requirement: Requirement) -> bool:
    """Check semantic/topic alignment using stems, concept groups, and safe domain anchors."""
    question_words = _extract_words(text)
    req_words = _extract_words(
        f"{requirement.title} {requirement.description} {requirement.evidence_quote or ''}"
    )
    q_stems = {_stem(w) for w in question_words if len(w) > 3 and w not in _SCAFFOLDING_WORDS}
    r_stems = {_stem(w) for w in req_words if len(w) > 3 and w not in _SCAFFOLDING_WORDS}
    if q_stems & r_stems:
        return True
    q_concepts = _concepts_for_words(question_words)
    r_concepts = _concepts_for_words(req_words)
    if q_concepts & r_concepts:
        return True
    req_haystack = f"{requirement.title} {requirement.description}".casefold()
    cand_haystack = text.casefold()
    return any(
        marker in cand_haystack and marker in req_haystack
        for marker in ("deadline", "budget", "provider", "date", "platform", "access", "payment", "load", "fast", "auth", "login")
    )


def _contains_term(haystack: str, term: str) -> bool:
    if "." in term or "/" in term or "-" in term:
        return bool(re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack))
    return bool(re.search(rf"\b{re.escape(term)}\b", haystack))


def _extract_words(text: str) -> set[str]:
    words: set[str] = set()
    for token in _WORD.findall(text):
        lowered = token.casefold()
        if _INTERNAL_ID_TOKEN.match(lowered):
            continue
        for piece in lowered.split("-"):
            if len(piece) >= 3:
                words.add(piece)
    return words


def _concepts_for_words(words: set[str]) -> set[int]:
    stems = {_stem(word) for word in words}
    matched: set[int] = set()
    for idx, group in enumerate(_CONCEPT_GROUPS):
        if (words & group) or (stems & {_stem(member) for member in group}):
            matched.add(idx)
    return matched


def _stem(word: str) -> str:
    lowered = word.casefold()
    for suffix in ("ings", "ing", "ied", "ies", "ed", "es", "er", "ly", "s"):
        if len(lowered) > len(suffix) + 3 and lowered.endswith(suffix):
            return lowered[: -len(suffix)] + ("y" if suffix in {"ied", "ies"} else "")
    return lowered
