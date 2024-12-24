import concurrent.futures
import os
import subprocess

from dataset.utils import extract_plugin_name, load_json


def preprocess_file_path(plugin_name: str, file_path: str) -> list[str]:
    """
    For cases where tags are included in file_path, skip and explain as follows
    "files": [
        {
            "cp": [
                "tags/1.9.3.3"
            ],
            "mod": [
                "tags/1.9.3.3/admin/forms/forms-export.php",
                "tags/1.9.3.3/advanced-forms.php",
                "tags/1.9.3.3/readme.txt",
                "trunk/admin/forms/forms-export.php",
                "trunk/advanced-forms.php",
                "trunk/readme.txt"
            ]
        }
    ],
    Here, the file is actually copied from trunk to tags, and then modified, so there will be multiple pairs of the same file modification.
    Only diff the files in trunk are needed.
    """
    if file_path.startswith("tags/"):
        return None

    # ? forget about this
    # if file_path.startswith(f"{plugin_name}/tags/"):
    #     file_path = "/".join(file_path.split("/")[3:])

    if file_path.startswith(f"{plugin_name}"):
        return [file_path]

    if file_path.startswith("trunk/"):
        return [f"{plugin_name}/{file_path}"]

    possible_paths = [
        f"{plugin_name}/trunk/{file_path}",
        f"{plugin_name}/{file_path}",
    ]

    return possible_paths


def get_svn_diff(
    plugin_name, file_path, prev_version, patched_version, output_dir: str
) -> bool:
    base_url = "https://plugins.svn.wordpress.org"

    possible_paths = preprocess_file_path(plugin_name, file_path)
    if not possible_paths:
        return False

    # Handle revision containing tags: "3.8.11.8/2761481"
    prev_version = prev_version.split("/")[-1]
    patched_version = patched_version.split("/")[-1]

    for path in possible_paths:
        svn_url = f"{base_url}/{path}"

        output_file = f"{output_dir}/{plugin_name}/{prev_version}_{patched_version}/{path}.patch"
        os.makedirs(os.path.dirname(output_file), exist_ok=True)

        cmd = f"svn diff -r {prev_version}:{patched_version} {svn_url} > {output_file}"

        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True
            )
            # Check if the command was successful
            if result.returncode == 0:
                # Check if the output file is not empty
                if (
                    os.path.exists(output_file)
                    and os.path.getsize(output_file) > 0
                ):
                    return True
        except subprocess.SubprocessError:
            continue

    return False


def process_diff_task(
    task_args: tuple[str, str, str, str, str, str],
) -> tuple[str, bool]:
    """
    Worker function to process a single SVN diff task
    Returns: Tuple of (file_path, success_status)
    """
    (
        plugin_name,
        file_path,
        prev_version,
        patched_version,
        output_dir,
    ) = task_args
    print(f"Getting diff for file: {file_path}")
    result = get_svn_diff(
        plugin_name,
        file_path,
        prev_version,
        patched_version,
        output_dir,
    )
    if not result:
        print(f"Error: Could not find diff of the file path: {file_path}")
    return file_path, result


def download_diffs(metadata_file: str, changeset_file: str, output_dir: str):
    metedatas = load_json(metadata_file)
    changeset_datas = load_json(changeset_file)
    id_to_name = extract_plugin_name(metedatas, changeset_datas)

    diff_tasks = []

    for entry in changeset_datas:
        id = entry["id"]

        # To obtain a diff for a plugin
        # if id != "4b0e763e-f03e-41fb-8c6c-4de5d3acae00":
        #     continue

        if not (
            len(entry["changeset_links"])
            == len(entry["files"])
            == len(entry["previous_versions"])
            == len(entry["patched_versions"])
        ):
            print(f"Inconsistent data for vulnerability {id}")
            continue

        for i, (
            changeset_url,
            file_info,
            prev_version,
            patched_version,
        ) in enumerate(
            zip(
                entry["changeset_links"],
                entry["files"],
                entry["previous_versions"],
                entry["patched_versions"],
            )
        ):
            plugin_name = id_to_name[id]

            print(f"\nQueuing changeset: {changeset_url}")
            print(
                f"Previous version: {prev_version}, Patched version: {patched_version}"
            )

            if "mod" in file_info:
                for file_path in file_info["mod"]:
                    task_args = (
                        plugin_name,
                        file_path,
                        prev_version,
                        patched_version,
                        output_dir,
                    )
                    diff_tasks.append(task_args)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_file = {
            executor.submit(process_diff_task, task): task[1]
            for task in diff_tasks
        }

        for future in concurrent.futures.as_completed(future_to_file):
            file_path = future_to_file[future]
            try:
                file_path, _ = future.result()
            except Exception as e:
                print(f"Task for {file_path} generated an exception: {e}")


if __name__ == "__main__":
    metadata_file = "data/Privilege_Escalation_metadata.json"
    changeset_file = "data/Privilege_Escalation_changeset.json"
    output_dir = "samples"
    download_diffs(metadata_file, changeset_file, output_dir)
