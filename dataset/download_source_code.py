import concurrent.futures
import os
import subprocess

from .utils import extract_plugin_name, load_json


def svn_export(
    revision_number: str, name: str, target_folder: str
) -> tuple[bool, str]:
    if os.path.exists(target_folder):
        return (True, "Already exists, skip")

    link = f"https://plugins.svn.wordpress.org/{name}/trunk"
    try:
        output = subprocess.run(
            f"svn export -r {revision_number} {link} {target_folder}",
            shell=True,
            capture_output=True,
            text=True,
        )
        if f"Exported revision {revision_number}" in output.stdout:
            return (True, output.stdout)
        else:
            return (False, output.stdout)
    except Exception as e:
        print(f"Error: {e}")
        return (False, e)


def download_single(args: tuple) -> tuple[bool, str, str]:
    id, revision_number, name, target_folder = args
    revision_number = revision_number.split("/")[-1]
    task_id = f"{name}_{revision_number}"

    result = svn_export(
        revision_number,
        name,
        f"{target_folder}/{task_id}",
    )

    if result[0] and result[1] != "Already exists, skip":
        print(f"Downloaded {task_id} to {target_folder}\n")
        return (True, task_id, id, result[1])
    elif result[0] and result[1] == "Already exists, skip":
        print(f"Skipping {task_id} - already exists\n")
        return (True, task_id, id, result[1])
    else:
        print(f"Failed to download {task_id}\n")
        return (False, task_id, id, result[1])


def download_source_code(
    metadata_file: str, changeset_file: str, target_folder: str
):
    metedatas = load_json(metadata_file)
    changeset_datas = load_json(changeset_file)
    failed_tasks = []

    id_to_name = extract_plugin_name(metedatas, changeset_datas)

    if not os.path.exists(target_folder):
        os.makedirs(target_folder)

    tasks = []
    for changeset_data in changeset_datas[:5]:
        id = changeset_data["id"]
        revision_numbers = changeset_data["previous_versions"]
        name = id_to_name[id]

        for revision_number in revision_numbers:
            tasks.append((id, revision_number, name, target_folder))

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(download_single, tasks)

        for success, task_id, id, run_output in results:
            if not success:
                failed_tasks.append(
                    {
                        "id": id,
                        "task_id": task_id,
                        "run_output": run_output,
                    }
                )

    if failed_tasks:
        failed_file = os.path.join(target_folder, "failed_downloads.txt")
        with open(failed_file, "w") as f:
            for task in failed_tasks:
                f.write(f"{task}\n")
        print(f"\nFailed downloads saved to: {failed_file}")
        print(f"Total failed downloads: {len(failed_tasks)}")


if __name__ == "__main__":
    download_source_code(
        "data/Privilege_Escalation_metadata.json",
        "data/Privilege_Escalation_changeset.json",
        "data/Privilege_Escalation_Projects",
    )
