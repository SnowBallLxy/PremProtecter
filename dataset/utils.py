import json


def load_json(file: str) -> list:
    with open(file) as f:
        return json.load(f)


def extract_plugin_name(metedatas: list, changeset_datas: list) -> dict:
    id_to_name = {}
    for changeset_data in changeset_datas:
        id = changeset_data["id"]
        for metadata in metedatas:
            if metadata["id"] == id:
                id_to_name[id] = metadata["software"][0]["slug"]
    return id_to_name
