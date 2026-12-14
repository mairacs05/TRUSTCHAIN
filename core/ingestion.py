from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile
import stat

from core.validation import validate_file, MAX_FILE_SIZE


MAX_ARCHIVE_SIZE = 250 * 1024 * 1024
MAX_TOTAL_SIZE = 500 * 1024 * 1024
MAX_ENTRIES = 200
MAX_COMPRESSION_RATIO = 100


def ingest_zip(data: bytes) -> dict:

    result = {
        "status": "success",
        "accepted": [],
        "rejected": [],
        "warnings": []
    }

    def reject_archive(message):
        result["status"] = "rejected"
        result["accepted"] = []
        result["warnings"].append(message)
        return result

    if len(data) > MAX_ARCHIVE_SIZE:
        return reject_archive("Archive exceeds 250 MB limit.")

    try:
        with ZipFile(BytesIO(data)) as archive:

            members = archive.infolist()

            if len(members) > MAX_ENTRIES:
                return reject_archive("Too many archive entries.")

            total_size = sum(
                member.file_size for member in members
            )

            if total_size > MAX_TOTAL_SIZE:
                return reject_archive(
                    "Unsafe total decompressed size."
                )

            seen = set()

            for member in members:

                if member.is_dir():
                    continue

                name = member.filename.replace("\\", "/")
                path = PurePosixPath(name)
                mode = member.external_attr >> 16

                reason = None

                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or ":" in name
                    or "\x00" in name
                ):
                    reason = "Unsafe archive path."

                elif stat.S_ISLNK(mode):
                    reason = "Symbolic link rejected."

                elif name.casefold() in seen:
                    reason = "Duplicate archive entry."

                elif member.flag_bits & 1:
                    reason = "Encrypted entry rejected."

                elif member.file_size > MAX_FILE_SIZE:
                    reason = "Entry exceeds file size limit."

                elif (
                    member.file_size
                    / max(member.compress_size, 1)
                    > MAX_COMPRESSION_RATIO
                ):
                    reason = "Unsafe compression ratio."

                seen.add(name.casefold())

                if reason:
                    result["rejected"].append({
                        "filename": name,
                        "reason": reason
                    })
                    continue

                try:
                    with archive.open(member) as entry:
                        content = entry.read(MAX_FILE_SIZE + 1)

                    validation = validate_file(name, content)

                    if validation["valid"]:
                        result["accepted"].append({
                            "filename": name,
                            "data": content
                        })
                    else:
                        result["rejected"].append({
                            "filename": name,
                            "reason": validation["message"]
                        })

                except Exception:
                    result["rejected"].append({
                        "filename": name,
                        "reason": "Entry could not be read."
                    })

    except Exception:
        return reject_archive("Invalid or corrupted ZIP archive.")

    if result["rejected"]:
        result["status"] = (
            "partial" if result["accepted"] else "rejected"
        )
    elif not result["accepted"]:
        result["status"] = "rejected"
        result["warnings"].append("No supported files found.")

    return result
from pathlib import Path
from itertools import islice


MAX_FOLDER_ENTRIES = 500


def ingest_folder(folder_path: str) -> dict:

    result = {
        "status": "success",
        "accepted": [],
        "rejected": [],
        "warnings": []
    }

    try:
        root = Path(folder_path).resolve(strict=True)

        if not root.is_dir():
            raise ValueError("Not a directory")

    except (OSError, ValueError):
        result["status"] = "rejected"
        result["warnings"].append("Invalid folder path.")
        return result

    total_size = 0

    try:
        for index, path in enumerate(
            islice(root.iterdir(), MAX_FOLDER_ENTRIES + 1)
        ):

            if index >= MAX_FOLDER_ENTRIES:
                result["warnings"].append(
                    "Folder entry limit reached."
                )
                break

            try:
                if path.is_symlink():
                    result["rejected"].append({
                        "filename": path.name,
                        "reason": "Symbolic link rejected."
                    })
                    continue

                if not path.is_file():
                    continue

                if not path.resolve().is_relative_to(root):
                    raise ValueError("Unsafe file path.")

                if len(result["accepted"]) >= MAX_ENTRIES:
                    result["warnings"].append(
                        "Maximum accepted file count reached."
                    )
                    break

                if path.stat().st_size > MAX_FILE_SIZE:
                    raise ValueError("File exceeds size limit.")

                with path.open("rb") as file:
                    data = file.read(MAX_FILE_SIZE + 1)

                validation = validate_file(path.name, data)

                if not validation["valid"]:
                    raise ValueError(validation["message"])

                if total_size + len(data) > MAX_TOTAL_SIZE:
                    result["warnings"].append(
                        "Total scan size limit reached."
                    )
                    break

                total_size += len(data)

                result["accepted"].append({
                    "filename": path.name,
                    "data": data
                })

            except (OSError, ValueError) as error:
                result["rejected"].append({
                    "filename": path.name,
                    "reason": str(error)
                })

    except OSError:
        result["warnings"].append(
            "Folder could not be fully accessed."
        )

    if not result["accepted"]:
        result["status"] = "rejected"

    elif result["rejected"] or result["warnings"]:
        result["status"] = "partial"

    return result
