import concurrent.futures
import os
import subprocess

from .utils import extract_plugin_name, load_json


def svn_export(revision_number: str, name: str, target_folder: str) -> bool:
    link = f"https://plugins.svn.wordpress.org/{name}/trunk"
    try:
        output = subprocess.run(
            f"svn export -r {revision_number} {link} {target_folder}",
            shell=True,
            capture_output=True,
            text=True,
        )
        if f"Exported revision {revision_number}" in output.stdout:
            return True
        else:
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def download_single(args: tuple) -> None:
    revision_number, name, target_folder = args
    revision_number = revision_number.split("/")[-1]

    result = svn_export(
        revision_number,
        name,
        f"{target_folder}/{name}_{revision_number}",
    )

    if result:
        print(f"Downloaded {name}_{revision_number} to {target_folder}")
    else:
        print(f"Failed to download {name}_{revision_number}")


def download_source_code(metadata_file: str, changeset_file: str, target_folder: str):
    metedatas = load_json(metadata_file)
    changeset_datas = load_json(changeset_file)

    id_to_name = extract_plugin_name(metedatas, changeset_datas)

    if not os.path.exists(target_folder):
        os.makedirs(target_folder)

    tasks = []
    for changeset_data in changeset_datas:
        id = changeset_data["id"]
        revision_numbers = changeset_data["previous_versions"]
        name = id_to_name[id]

        for revision_number in revision_numbers:
            tasks.append((revision_number, name, target_folder))

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        executor.map(download_single, tasks)


if __name__ == "__main__":
    download_source_code(
        "data/Privilege_Escalation_metadata.json",
        "data/Privilege_Escalation_changeset.json",
        "data/Privilege_Escalation_Projects",
    )
