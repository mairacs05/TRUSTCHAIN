"""C2PA provenance: check the digital signature stored inside a file.

Statuses:
  valid        signature and content hash are correct
  invalid      a signature exists but the file or signature was altered
  absent       no credential in the file (says nothing about tampering)
  unsupported  this file type cannot carry a credential we can read
  error        the check could not be completed
"""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import json

import c2pa


TRUST_DIR = Path(__file__).resolve().parent.parent / "config" / "trust"

MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".pdf": "application/pdf",
    ".docx": "docx",
    ".pptx": "pptx",
}

# IPTC digital source types that declare AI involvement.
AI_SOURCE_TYPES = {
    "trainedAlgorithmicMedia": "Created by a generative AI model",
    "compositeWithTrainedAlgorithmicMedia":
        "Edited or combined with generative AI",
}

SOURCE_TYPES = {
    **AI_SOURCE_TYPES,
    "digitalCapture": "Captured with a digital camera",
    "computationalCapture": "Captured with a camera (computational)",
    "digitalCreation": "Created by a person using software",
    "humanEdits": "Edited by a person",
    "composite": "Combined from several sources",
    "algorithmicMedia": "Created by an algorithm, not trained AI",
}

PROBLEMS = {
    "assertion.dataHash.mismatch":
        "The content changed after it was signed.",
    "assertion.bmffHash.mismatch":
        "The content changed after it was signed.",
    "assertion.boxesHash.mismatch":
        "The content changed after it was signed.",
    "assertion.hashedURI.mismatch":
        "The signed details were changed.",
    "claimSignature.mismatch":
        "The digital signature does not match.",
    "signingCredential.expired":
        "The signing certificate had expired.",
    "signingCredential.revoked":
        "The signing certificate was revoked.",
    "signingCredential.invalid":
        "The signing certificate is not acceptable.",
}


@lru_cache(maxsize=1)
def _context():
    settings = {
        # Never contact a server named inside an untrusted file.
        "verify": {"remote_manifest_fetch": False, "ocsp_fetch": False},
    }
    anchors = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(TRUST_DIR.glob("*.pem"))
    )
    if anchors.strip():
        settings["verify"]["verify_trust"] = True
        settings["trust"] = {"trust_anchors": anchors}
    return c2pa.Context.from_dict(settings)


def _result(status, reason, **extra):
    return {
        "status": status,
        "signer_trusted": None,
        "signer": None,
        "signed_with": None,
        "signed_at": None,
        "source_type": None,
        "declares_ai": False,
        "claims": [],
        "problems": [],
        "reason": reason,
        "sdk_version": c2pa.sdk_version(),
        **extra,
    }


def _read_claims(manifest):
    """Turn the signed actions into short readable claims."""
    claims, source_type = [], None
    for assertion in manifest.get("assertions", []):
        if not str(assertion.get("label", "")).startswith("c2pa.actions"):
            continue
        for action in (assertion.get("data") or {}).get("actions", []):
            name = str(action.get("action", "")).split(".")[-1]
            source = str(
                action.get("digitalSourceType") or "").split("/")[-1]
            claims.append({
                "action": name.replace("_", " ").capitalize(),
                "source": SOURCE_TYPES.get(source) or source or None,
            })
            if source and (source_type is None or source in AI_SOURCE_TYPES):
                source_type = source
    return claims, source_type


def verify_c2pa(filename: str, data: bytes) -> dict:
    mime = MIME_TYPES.get(Path(filename).suffix.lower())
    if mime is None:
        return _result(
            "unsupported",
            "This file type cannot carry a C2PA credential.")

    try:
        with c2pa.Reader(mime, BytesIO(data), context=_context()) as reader:
            state = reader.get_validation_state()
            store = json.loads(reader.json())
    except Exception as error:
        text = f"{type(error).__name__} {error}"
        if "ManifestNotFound" in text:
            return _result(
                "absent",
                "No digital credential was found. Most files do not "
                "have one, so this is not a sign of tampering.")
        if "RemoteManifest" in text:
            return _result(
                "absent",
                "The credential is stored online and was not fetched, "
                "because scans stay on this computer.")
        if "NotSupported" in text or "UnsupportedType" in text:
            return _result(
                "unsupported",
                "This file type cannot carry a C2PA credential.")
        return _result(
            "error", "The digital credential could not be read.")

    manifest = store.get("manifests", {}).get(
        store.get("active_manifest"), {})
    signature = manifest.get("signature_info") or {}
    generators = manifest.get("claim_generator_info") or [{}]
    claims, source_type = _read_claims(manifest)
    codes = [
        item.get("code", "")
        for item in store.get("validation_status") or []
    ]
    problems = list(dict.fromkeys(
        PROBLEMS.get(code, f"Validation failed: {code}")
        for code in codes if code != "signingCredential.untrusted"
    ))

    details = {
        "signer": signature.get("common_name") or signature.get("issuer"),
        "signed_with": generators[0].get("name"),
        "signed_at": signature.get("time"),
        "source_type": SOURCE_TYPES.get(source_type, source_type),
        "declares_ai": source_type in AI_SOURCE_TYPES,
        "claims": claims,
    }

    if state not in ("Valid", "Trusted"):
        return _result(
            "invalid",
            problems[0] if problems
            else "The digital credential failed validation.",
            **{**details, "signer_trusted": False, "problems": problems})

    trusted = state == "Trusted"
    return _result(
        "valid",
        "The signature is correct and the signer is on the trust list."
        if trusted else
        "The signature is correct, but the signer is not on the "
        "trust list, so their identity is not confirmed.",
        **{**details, "signer_trusted": trusted})
