"""Create C2PA demo images for every signature result.

Two certificate authorities are generated in memory. The public root of the
first one is saved to config/trust, so its signer counts as trusted, like an
organisation adding its own cameras. The second stays unknown. Private keys
are never written to disk, so nobody can sign new files with them.
"""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
import json

from PIL import Image, ImageDraw
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
import c2pa

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "fixtures"
TRUSTED_ROOT = ROOT / "config" / "trust" / "trustchain_demo_root.pem"
IPTC = "http://cv.iptc.org/newscodes/digitalsourcetype/"


def name(common):
    return x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "PK"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "TRUSTCHAIN Test"),
        x509.NameAttribute(NameOID.COMMON_NAME, common),
    ])


def make_signer(label):
    now = datetime.now(timezone.utc) - timedelta(days=2)
    end = now + timedelta(days=3650)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    key = ec.generate_private_key(ec.SECP256R1())

    def usage(ca):
        return x509.KeyUsage(
            digital_signature=not ca, content_commitment=False,
            key_encipherment=False, data_encipherment=False,
            key_agreement=False, key_cert_sign=ca, crl_sign=ca,
            encipher_only=False, decipher_only=False)

    ca_id = x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key())
    ca = (
        x509.CertificateBuilder()
        .subject_name(name(f"{label} Root"))
        .issuer_name(name(f"{label} Root"))
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now).not_valid_after(end)
        .add_extension(x509.BasicConstraints(True, None), True)
        .add_extension(usage(True), True)
        .add_extension(ca_id, False)
        .sign(ca_key, hashes.SHA256())
    )
    leaf = (
        x509.CertificateBuilder()
        .subject_name(name(f"{label} Signer"))
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now).not_valid_after(end)
        .add_extension(x509.BasicConstraints(False, None), True)
        .add_extension(usage(False), True)
        .add_extension(x509.ExtendedKeyUsage(
            [ExtendedKeyUsageOID.EMAIL_PROTECTION]), False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(
            key.public_key()), False)
        .add_extension(x509.AuthorityKeyIdentifier
                       .from_issuer_subject_key_identifier(ca_id), False)
        .sign(ca_key, hashes.SHA256())
    )
    pem = serialization.Encoding.PEM
    chain = (leaf.public_bytes(pem) + ca.public_bytes(pem)).decode()
    private = key.private_bytes(
        pem, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()).decode()
    signer = c2pa.Signer.from_info(c2pa.C2paSignerInfo(
        c2pa.C2paSigningAlg.ES256, chain.encode(), private.encode(), None))
    return signer, ca.public_bytes(pem)


def picture():
    image = Image.new("RGB", (640, 480), (205, 222, 235))
    draw = ImageDraw.Draw(image)
    draw.ellipse((470, 50, 560, 140), fill=(245, 190, 90))
    draw.polygon([(0, 400), (200, 170), (380, 400)], fill=(84, 110, 122))
    draw.polygon([(230, 400), (430, 220), (640, 400)], fill=(62, 84, 96))
    draw.rectangle((0, 400, 640, 480), fill=(96, 130, 100))
    return image


def encode(image, fmt):
    buffer = BytesIO()
    image.save(buffer, fmt, **({"quality": 92} if fmt == "JPEG" else {}))
    return buffer.getvalue()


def sign(data, mime, source, title, tool, signer):
    manifest = {
        "claim_generator_info": [{"name": tool, "version": "1.0"}],
        "title": title,
        "format": mime,
        "assertions": [{
            "label": "c2pa.actions",
            "data": {"actions": [{
                "action": "c2pa.created",
                "digitalSourceType": IPTC + source,
            }]},
        }],
    }
    output = BytesIO()
    with c2pa.Builder.from_json(json.dumps(manifest)) as builder:
        builder.sign(signer, mime, BytesIO(data), output)
    return output.getvalue()


def tamper(data):
    """Change pixel bytes near the end without touching the manifest."""
    changed = bytearray(data)
    for offset in range(len(changed) - 400, len(changed) - 380):
        changed[offset] = (changed[offset] ^ 0x15) or 1
    return bytes(changed)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jpeg = encode(picture(), "JPEG")
    png = encode(picture(), "PNG")
    trusted, root = make_signer("TRUSTCHAIN Demo")
    unknown, _ = make_signer("Unknown Studio")
    TRUSTED_ROOT.write_bytes(root)
    signed = sign(jpeg, "image/jpeg", "digitalCapture",
                  "signed_photo.jpg", "TRUSTCHAIN Demo Camera", trusted)
    files = {
        "unsigned_photo.jpg": jpeg,
        "signed_photo.jpg": signed,
        "tampered_photo.jpg": tamper(signed),
        "signed_ai_image.png": sign(
            png, "image/png", "trainedAlgorithmicMedia",
            "signed_ai_image.png", "TRUSTCHAIN Demo AI Generator", trusted),
        "unknown_signer.jpg": sign(
            jpeg, "image/jpeg", "digitalCapture",
            "unknown_signer.jpg", "Unknown Camera App", unknown),
    }
    for filename, data in files.items():
        (OUT / filename).write_bytes(data)
        print(filename, len(data))


if __name__ == "__main__":
    main()
