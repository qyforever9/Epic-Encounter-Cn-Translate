"""Build the Derpy V269 Simplified Chinese add-on from the unpacked resources."""

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from uuid import UUID, uuid5
from xml.etree import ElementTree as XML

from build import CHINESE, CORE, FOLDER as EE_FOLDER, HANDLE, MOD as EE_MOD, ORIGINS, PARAM, ROOT, TAG, UNPACKED
from build import NUMBER as MEASUREMENT
from build import keyed_lsb, lsb_localization, metadata_bytes, xml_bytes
from skills import ENTRY, FIELD


NAME = "DerpyEEChineseLocalization"
ADDON_ID = UUID("67b98a09-d45e-4f51-a676-ba51abe7a294")
ADDON_VERSION = str(268435458)  # DOS2 1.0.0.2
FOLDER = f"{NAME}_{ADDON_ID}"
DESTINATION = ROOT / "modding" / NAME
SOURCE = UNPACKED / "Derpy's EE2 tweaks V269"
DERPY_FOLDER = "Derpy's EE2 tweaks"
SOURCE_MOD = SOURCE / "Mods" / DERPY_FOLDER
SOURCE_PUBLIC = SOURCE / "Public" / DERPY_FOLDER
DECODED = UNPACKED / ".derpy-lsx"
CATALOG = UNPACKED / ".derpy-catalog.json"
TRANSLATIONS = Path(__file__).with_name("derpy.json")
MODULE = Path("Mods", FOLDER)
TEXT_FIELDS = ("DisplayName", "Description", "StatsDescription")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
LUA_VALUE = r'"([^"\\]*)"'
LUA_TEXT = r"(Description|DisplayName|Name|Label)\s*=\s*" + LUA_VALUE
LOCATION = Path("Story/RawFiles/Lua")


def metadata():
    ee_meta = EE_MOD / "Mods" / EE_FOLDER / "meta.lsx"
    root = XML.parse(ee_meta).getroot()
    info = root.find(".//node[@id='ModuleInfo']")
    upstream = XML.parse(SOURCE_MOD / "meta.lsx").find(".//node[@id='ModuleInfo']")
    if (upstream.find("attribute[@id='UUID']").get("value"),
            upstream.find("attribute[@id='Version']").get("value")) != (
                "0701303b-719f-40e6-b554-3f6515b08268", "268435726"):
        raise ValueError("Unexpected Derpy module UUID or version")
    deps = root.find(".//node[@id='Dependencies']/children")
    deps.clear()
    for source in (upstream, deepcopy(info)):
        node = XML.SubElement(deps, "node", id="ModuleShortDesc")
        for field in ("Folder", "MD5", "Name", "UUID", "Version"):
            node.append(deepcopy(source.find(f"attribute[@id='{field}']")))
    for field, value in {
        "Description": "Derpy's EE2 tweaks V269 简体中文翻译。",
        "Folder": FOLDER, "Name": NAME, "UUID": str(ADDON_ID), "Version": ADDON_VERSION,
    }.items():
        info.find(f"attribute[@id='{field}']").set("value", value)
    return root


def ref_tables():
    stock = {}
    for package in (CORE, ORIGINS, SOURCE.name):
        folder = SOURCE_PUBLIC if package == SOURCE.name else UNPACKED / package / "Public" / package
        for path in sorted((folder / "Stats/Generated/Data").glob("*.txt")):
            entries = ENTRY.split(path.read_text(encoding="utf-8-sig"))
            for body in entries[2::2]:
                fields = dict(FIELD.findall(body))
                for field in TEXT_FIELDS:
                    key, text = fields.get(field), fields.get(field + "Ref")
                    if key and text and re.search("[a-z]", text, re.I):
                        if package != SOURCE.name:
                            stock[key] = text
                        elif stock.get(key) != text:
                            yield f"{path.stem.removeprefix('Skill_')}_{field}.lsb", key, text


def skill_properties():
    text = (SOURCE_MOD / LOCATION / "SourceVamp.lua").read_text(encoding="utf-8-sig")
    return re.findall(r'Ext\.StatAddCustomDescription\(' + LUA_VALUE + r', "SkillProperties", ' + LUA_VALUE, text)


def read_lua(add):
    def source(name):
        return (SOURCE_MOD / LOCATION / name).read_text(encoding="utf-8-sig")

    skills = {}
    skill_ids = {}
    for line in source("SkillTextPatching.lua").splitlines():
        declaration = re.fullmatch(r'\s*local (\w+) = Ext.GetStat\(' + LUA_VALUE + r'\)', line)
        if declaration:
            skill_ids[declaration[1]] = declaration[2]
        entry = re.fullmatch(r"\s*(\w+)\." + LUA_TEXT + r"\s*", line)
        if entry:
            skills[skill_ids[entry[1]], entry[2]] = entry[3]
    for skill, body in re.findall(r"^    (\w+) = \{(.*?)^    \}", source("SkillTextPatchingPartTwo.lua"), re.M | re.S):
        for field, value in re.findall(LUA_TEXT, body):
            skills[skill, field] = value
    assert len(skills) >= 285, len(skills)
    patch = defaultdict(dict)
    for (skill, field), english in skills.items():
        patch[skill][field] = [english, add(f"Lua/{skill}/{field}", english)]

    ui = defaultdict(dict)
    pips = source("PipsFancyUIStuff.lua")
    for node, x, y, body in re.findall(
        r'^StatsTab\.AddNodeStat\("([^"]+)", (\d+), (\d+), [^\n]+\{(.*?)^\}\)', pips, re.M | re.S
    ):
        for field, value in re.findall(LUA_TEXT, body):
            ui[f"{node}_Node_{x}.{y}"][field] = value
    for node, field, value in re.findall(r'StatsTab\.STATS\["([^"]+)"\]\.' + LUA_TEXT, pips):
        ui[node][field] = value
    assert sum(map(len, ui.values())) >= 130
    ascensions = {node: {field: [value, add(f"Epip/{node}/{field}", value)]
                         for field, value in fields.items()} for node, fields in ui.items()}

    tooltips = {}
    for script, kind in (
        ("Ice&Fire.lua", "Talent"),
        ("PotionTooltips.lua", "Item"),
        ("SourceVamp.lua", "Skill"),
    ):
        values = ([value for _, value in skill_properties()] if kind == "Skill"
                  else [value for _, value in re.findall(LUA_TEXT, source(script))])
        tooltips[kind] = {value: add(f"Tooltip/{script}", value) for value in values}
    assert all(tooltips.values())
    return {"skills": dict(patch), "ascensions": ascensions, "tooltips": tooltips}


def lua_literal(value):
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "{" + ", ".join(map(lua_literal, value)) + "}"
    return "{\n" + "".join(f"[{lua_literal(k)}] = {lua_literal(v)},\n" for k, v in value.items()) + "}"


def translation_id(english):
    return sha256(english.encode()).hexdigest()[:20]


def quantities(text):
    text = TAG.sub(" ", text)
    return (
        Counter(NUMBER.findall(text)),
        Counter((number, "%" if unit in "%％" else "m") for number, unit in MEASUREMENT.findall(text)),
    )


def build(catalog_only=False):
    if not DECODED.is_dir():
        raise FileNotFoundError(f"Convert the original LSF files to LSX at {DECODED} before building")
    files = {MODULE / "meta.lsx": metadata_bytes(metadata())}
    catalog = {}
    translations = {} if catalog_only else json.loads(TRANSLATIONS.read_text(encoding="utf-8"))
    chinese = {}

    def add(key, english, handle=None):
        text_id = translation_id(english)
        handle = handle or "h" + str(uuid5(ADDON_ID, f"{key}/{text_id}")).replace("-", "g")
        if not re.search("[a-z]", TAG.sub("", english), re.I):
            return handle
        catalog.setdefault(text_id, {"key": key, "en": english})
        if not catalog_only:
            value = translations[text_id]
            if not CHINESE.search(value):
                raise ValueError(f"Missing Chinese text: {key}")
            if Counter(PARAM.findall(english)) != Counter(PARAM.findall(value)):
                raise ValueError(f"Placeholder mismatch: {key}")
            if Counter(TAG.findall(english)) != Counter(TAG.findall(value)):
                raise ValueError(f"Markup mismatch: {key}")
            if quantities(english) != quantities(value):
                raise ValueError(f"Numeric mismatch: {key}")
            if handle in chinese and chinese[handle] != value:
                raise ValueError(f"Conflicting translations for {handle}: {key}")
            chinese[handle] = value
        return handle

    english_xml = XML.parse(SOURCE_MOD / "Localization/English/english.xml")
    # V269 repeats two handles with different text. Use their final definitions.
    english_entries = {entry.get("contentuid"): entry.text for entry in english_xml.getroot()}
    source_handles = set()
    for handle, text in english_entries.items():
        if text and handle:
            add(handle, text, handle)
            source_handles.add(handle)

    for path in sorted(DECODED.rglob("*.lsx")):
        for field in XML.parse(path).findall(".//attribute[@type='28']"):
            handle, text = field.get("handle", ""), field.get("value", "")
            # Only keep Derpy-added ResStr_* handles from .lsf templates/levels.
            # Standard h...g... handles in .derpy-lsx are unmodified vanilla NPC/item handles
            # inherited when Derpy edited level placements (e.g. Malady, The Red Prince);
            # overriding them in chinese.xml breaks official Chinese names globally ("Malady" -> "疾病").
            if (text and handle.startswith("ResStr_") and HANDLE.fullmatch(handle)
                    and handle not in source_handles
                    and field.get("id") in {"DisplayName", "Description", "OnUseDescription"}):
                add(f"{path.stem}/{field.get('id')}", text, handle)
                source_handles.add(handle)

    keyed = defaultdict(dict)
    src_handles = {}
    key_handles = {}
    seen = set()
    loc_stats = Path("Public", FOLDER, "Localization", "Stats")
    for path in sorted((SOURCE_PUBLIC / "Localization/Stats").glob("*.lsb")):
        for key, (english, raw_handle) in lsb_localization(path):
            known = raw_handle if HANDLE.fullmatch(raw_handle) else None
            handle = add(key, english, known)
            key_handles[key] = handle
            if not known:
                keyed[loc_stats / path.name][key] = (english, handle)
                if raw_handle and raw_handle != "ls::TranslatedStringRepository::s_HandleUnknown":
                    src_handles[key] = raw_handle
                    if not catalog_only and handle in chinese and raw_handle not in chinese:
                        chinese[raw_handle] = chinese[handle]
            seen.add(key)
    for filename, key, english in ref_tables():
        if key not in seen:
            h = add(key, english)
            keyed[loc_stats / filename][key] = (english, h)
            key_handles[key] = h
            seen.add(key)

    messages = MODULE / "Localization/Derpy_Messages.lsb"
    for path in sorted((SOURCE_MOD / "Story/RawFiles/Goals").glob("*.txt")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            literals = []
            if line.startswith("OpenMessageBox("):
                literals = re.findall(LUA_VALUE, line)
            if line.startswith("PROC_AMER_GEN_OpenQueuedMessageBox(") and ', "Choice", ' in line:
                literals = re.findall(LUA_VALUE, line)[1:]
            for value in literals:
                if " " in value:
                    handle = add(f"Message/{path.stem}", value)
                    keyed[messages][value] = (value, handle)

    journal = Path("Story/Journal/quest_prototypes.lsx")
    root = XML.parse(SOURCE_MOD / journal).getroot()
    for field in root.findall(".//attribute[@type='28']"):
        if value := field.get("value"):
            handle = add(f"Journal/{field.get('id')}", value)
            field.set("handle", handle)
            field.set("value", chinese.get(handle, value))
    files[MODULE / journal] = xml_bytes(root)

    dialog = Path("Story/Dialogs/KnowledgePotion.lsj")
    dialogue = json.loads((SOURCE_MOD / dialog).read_text(encoding="utf-8-sig"))
    for group in dialogue["save"]["regions"]["dialog"]["nodes"]:
        for node in group["node"]:
            for tagged in node.get("TaggedTexts", []):
                for rules in tagged.get("TaggedText", []):
                    for tag_text in rules.get("TagTexts", []):
                        for index, row in enumerate(tag_text.get("TagText", [])):
                            if text := row["TagText"].get("value"):
                                key = f"KnowledgePotion/{node['UUID']['value']}/{index}"
                                handle = add(key, text)
                                row["TagText"].update(handle=handle, value=chinese.get(handle, text))
    files[MODULE / dialog] = (json.dumps(dialogue, ensure_ascii=False, indent=2) + "\n").encode()

    lua = read_lua(add)
    if catalog_only:
        CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Catalogued {len(catalog)} distinct texts at {CATALOG}")
        return
    if translations.keys() != catalog.keys():
        raise ValueError("Translation catalog does not match the extracted V269 resources")
    assert len(chinese) >= 950 and sum(map(len, keyed.values())) >= 125
    chinese["h" + str(ADDON_ID).replace("-", "g")] = "简体中文"
    for path, rows in keyed.items():
        localized = {key: (chinese.get(handle, text), handle) for key, (text, handle) in rows.items()}
        files[path] = keyed_lsb(localized)
        keyed[path] = localized

    # Export runtime L10N key mappings & Status IDs so SE v60 overrides engine-cached StatusPrototypes
    lua_keys = {}
    for rows in keyed.values():
        for key, (_, handle) in rows.items():
            if handle in chinese:
                lua_keys[key] = [handle, src_handles.get(key, "")]
    lua_statuses = {}
    for st_path in sorted((SOURCE_PUBLIC / "Stats/Generated/Data").glob("Status_*.txt")):
        st_parts = ENTRY.split(st_path.read_text(encoding="utf-8-sig"))
        for st_id, body in zip(st_parts[1::2], st_parts[2::2]):
            st_fields = dict(FIELD.findall(body))
            dn = st_fields.get("DisplayName", "").strip()
            ds = st_fields.get("Description", "").strip()
            # HippoRegen defines DescriptionRef without a Description key in Derpy's Status_CONSUME.txt
            if st_id == "HippoRegen" and not ds and "HippoRegen_Description" in key_handles:
                ds = "HippoRegen_Description"
            dn_h = key_handles.get(dn, "")
            ds_h = key_handles.get(ds, "")
            if dn_h or ds_h:
                lua_statuses[st_id] = [dn, dn_h, ds, ds_h]
    lua["keys"] = dict(sorted(lua_keys.items()))
    lua["statuses"] = dict(sorted(lua_statuses.items()))

    loc = XML.Element("contentList")
    for handle, value in sorted(chinese.items()):
        XML.SubElement(loc, "content", contentuid=handle).text = value
    files[MODULE / "Localization/Chinese/chinese.xml"] = xml_bytes(loc)
    files[MODULE / LOCATION / "Translations.lua"] = ("return " + lua_literal(lua) + "\n").encode()
    for path, data in files.items():
        target = DESTINATION / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        if path in keyed:
            assert dict(lsb_localization(target)) == keyed[path], path
    print(f"{len(chinese)} Chinese strings, {sum(map(len, keyed.values()))} keyed rows, "
          f"{len(lua['skills'])} runtime skills")


if __name__ == "__main__":
    build(sys.argv[1:] == ["--catalog"])
