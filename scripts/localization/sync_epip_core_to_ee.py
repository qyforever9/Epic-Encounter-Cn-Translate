"""Sync EpipEncounters core LSB / Lua TSK / Core Osiris UI translations into EEChineseLocalization."""

import json
from pathlib import Path
import sys
from uuid import UUID, uuid5
from xml.etree import ElementTree as XML

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))

from build import ADDON_ID, FOLDER, MOD, ROOT, xml_bytes
from build_derpy import lua_literal
from resources import lsb_localization

EPIP_CORE_PATH = Path(__file__).with_name("epip_core.json")
EE_MODULE = MOD / "Mods" / FOLDER
EE_XML_PATH = EE_MODULE / "Localization/Chinese/chinese.xml"
EE_LUA_DIR = EE_MODULE / "Story/RawFiles/Lua"
EE_TRANSLATIONS_LUA = EE_LUA_DIR / "Translations.lua"
EE_EPIP_LUA = EE_LUA_DIR / "EpipTranslations.lua"
EE_BOOTSTRAP_SERVER = EE_LUA_DIR / "BootstrapServer.lua"
EE_BOOTSTRAP_CLIENT = EE_LUA_DIR / "BootstrapClient.lua"


BOOTSTRAP_SERVER_CODE = '''local strings = Ext.Require("Translations.lua")
local okEpipReq, epipStrings = pcall(Ext.Require, "EpipTranslations.lua")
if not okEpipReq or type(epipStrings) ~= "table" then
    epipStrings = {}
end

local LANG_HANDLE = "h4cc1fe18g1dbfg485fga6dfg0812ebb0bf71"
local EPIP_SC_JSON = "Mods/EpipEncounters_7d32cb52-1cfd-4526-9b84-db4867bf9356/Localization/Epip/Simplified Chinese/EpipEncounters.json"

local function getTranslated(handle, fallback)
    if not handle or handle == "" then return fallback or "" end
    local ok, text = pcall(function()
        if Ext.L10N and Ext.L10N.GetTranslatedString then
            return Ext.L10N.GetTranslatedString(handle, fallback or "")
        end
        return Ext.GetTranslatedString(handle, fallback or "")
    end)
    if ok and type(text) == "string" then
        return text
    end
    return fallback or ""
end

local function registerKeyedL10N()
    if not strings.keys or not (Ext and Ext.L10N) then return false end
    local registered = false
    for key, info in pairs(strings.keys) do
        local handle, srcHandle = info[1], info[2]
        local text = getTranslated(handle, "")
        if text ~= "" then
            registered = true
            if Ext.L10N.CreateTranslatedStringHandle then
                pcall(Ext.L10N.CreateTranslatedStringHandle, handle, text)
            end
            if Ext.L10N.CreateTranslatedStringKey then
                pcall(Ext.L10N.CreateTranslatedStringKey, key, handle)
            end
            if Ext.L10N.CreateTranslatedString then
                pcall(Ext.L10N.CreateTranslatedString, handle, text)
                pcall(Ext.L10N.CreateTranslatedString, key, text)
            end
            if srcHandle and srcHandle ~= "" and srcHandle ~= handle then
                if Ext.L10N.CreateTranslatedStringHandle then
                    pcall(Ext.L10N.CreateTranslatedStringHandle, srcHandle, text)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, srcHandle, text)
                end
            end
        end
    end
    return registered
end

local function applyUIHandles()
    if not epipStrings.ui_handles or not (Ext and Ext.L10N) then return end
    for handle, fallbackText in pairs(epipStrings.ui_handles) do
        local text = getTranslated(handle, "")
        if text ~= "" then
            if Ext.L10N.CreateTranslatedStringHandle then
                pcall(Ext.L10N.CreateTranslatedStringHandle, handle, text)
            end
            if Ext.L10N.CreateTranslatedString then
                pcall(Ext.L10N.CreateTranslatedString, handle, text)
            end
        end
    end
end

local function syncStatuses()
    applyUIHandles()
    if not registerKeyedL10N() or not strings.statuses then return end
    local getStat = (Ext.Stats and Ext.Stats.Get) or Ext.GetStat
    local syncStat = Ext.Stats and Ext.Stats.Sync
    if not getStat then return end
    for statusId, info in pairs(strings.statuses) do
        local nameKey, _, descKey = info[1], info[2], info[3]
        local ok, stat = pcall(getStat, statusId)
        if ok and stat then
            if nameKey and nameKey ~= "" and (not stat.DisplayName or stat.DisplayName == "") then
                pcall(function() stat.DisplayName = nameKey end)
            end
            if descKey and descKey ~= "" and (not stat.Description or stat.Description == "") then
                pcall(function() stat.Description = descKey end)
            end
            if syncStat then
                pcall(syncStat, statusId, false)
            end
        end
    end
end

local function applyEpipTranslations()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    if not epipStrings.epip_json then return end

    local epip = Mods and Mods.EpipEncounters
    local textLib = epip and epip.Text
    local curLang = nil
    if textLib and textLib.GetCurrentLanguage then
        local okLang, lang = pcall(textLib.GetCurrentLanguage)
        if okLang and type(lang) == "string" and lang ~= "" then
            curLang = lang
        end
    end
    if curLang and curLang ~= "Chinese" and curLang ~= "Simplified Chinese" then
        return
    end
    local targetLang = curLang or "Chinese"

    if textLib and targetLang == "Chinese" and textLib.LoadLocalization then
        pcall(textLib.LoadLocalization, "Chinese", EPIP_SC_JSON)
    end

    for handle, cnText in pairs(epipStrings.epip_json) do
        if type(cnText) == "string" and cnText ~= "" then
            if textLib and textLib.SetTranslatedStringTranslation then
                pcall(textLib.SetTranslatedStringTranslation, handle, targetLang, cnText)
            end
            if Ext and Ext.L10N then
                if Ext.L10N.CreateTranslatedStringHandle then
                    pcall(Ext.L10N.CreateTranslatedStringHandle, handle, cnText)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, handle, cnText)
                end
            end
        end
    end

    if epipStrings.epip_string_keys and Ext and Ext.L10N then
        for key, handle in pairs(epipStrings.epip_string_keys) do
            local cnText = epipStrings.epip_json[handle]
            if cnText and cnText ~= "" then
                if Ext.L10N.CreateTranslatedStringKey then
                    pcall(Ext.L10N.CreateTranslatedStringKey, key, handle)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, key, cnText)
                end
            end
        end
    end
end

local function applyCoreOsiUI()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    if not epipStrings.core_osi_ui then return end
    if not (Osi and Osi.PROC_AMER_GEN_TSK_Add) then return end
    for key, cnText in pairs(epipStrings.core_osi_ui) do
        if type(cnText) == "string" and cnText ~= "" then
            pcall(Osi.PROC_AMER_GEN_TSK_Add, "EN", key, cnText)
        end
    end
end

Ext.RegisterListener("StatsLoaded", syncStatuses)

local osiHooksRegistered = false
local function registerOsiHooks()
    if osiHooksRegistered then return end
    if Ext.Osiris and Ext.Osiris.RegisterListener then
        pcall(Ext.Osiris.RegisterListener, "GameStarted", 2, "after", applyCoreOsiUI)
        pcall(Ext.Osiris.RegisterListener, "SavegameLoaded", 4, "after", applyCoreOsiUI)
        pcall(Ext.Osiris.RegisterListener, "RegionStarted", 1, "after", applyCoreOsiUI)
        osiHooksRegistered = true
    end
end
registerOsiHooks()

if Ext.Events and Ext.Events.GameStateChanged and Ext.Events.GameStateChanged.Subscribe then
    pcall(function()
        Ext.Events.GameStateChanged:Subscribe(function(e)
            if e and tostring(e.ToState) == "Running" then
                applyCoreOsiUI()
            end
        end)
    end)
end

Ext.RegisterListener("SessionLoaded", function()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    syncStatuses()
    applyEpipTranslations()
    registerOsiHooks()
end)
'''

BOOTSTRAP_CLIENT_CODE = '''local strings = Ext.Require("Translations.lua")
local okEpipReq, epipStrings = pcall(Ext.Require, "EpipTranslations.lua")
if not okEpipReq or type(epipStrings) ~= "table" then
    epipStrings = {}
end

local LANG_HANDLE = "h4cc1fe18g1dbfg485fga6dfg0812ebb0bf71"
local EPIP_SC_JSON = "Mods/EpipEncounters_7d32cb52-1cfd-4526-9b84-db4867bf9356/Localization/Epip/Simplified Chinese/EpipEncounters.json"

local function getTranslated(handle, fallback)
    if not handle or handle == "" then return fallback or "" end
    local ok, text = pcall(function()
        if Ext.L10N and Ext.L10N.GetTranslatedString then
            return Ext.L10N.GetTranslatedString(handle, fallback or "")
        end
        return Ext.GetTranslatedString(handle, fallback or "")
    end)
    if ok and type(text) == "string" then
        return text
    end
    return fallback or ""
end

local function hasChinese(text)
    return type(text) == "string" and string.find(text, "[\\228-\\233][\\128-\\191][\\128-\\191]") ~= nil
end

local function registerKeyedL10N()
    if not strings.keys or not (Ext and Ext.L10N) then return false end
    local registered = false
    for key, info in pairs(strings.keys) do
        local handle, srcHandle = info[1], info[2]
        local text = getTranslated(handle, "")
        if text ~= "" then
            registered = true
            if Ext.L10N.CreateTranslatedStringHandle then
                pcall(Ext.L10N.CreateTranslatedStringHandle, handle, text)
            end
            if Ext.L10N.CreateTranslatedStringKey then
                pcall(Ext.L10N.CreateTranslatedStringKey, key, handle)
            end
            if Ext.L10N.CreateTranslatedString then
                pcall(Ext.L10N.CreateTranslatedString, handle, text)
                pcall(Ext.L10N.CreateTranslatedString, key, text)
            end
            if srcHandle and srcHandle ~= "" and srcHandle ~= handle then
                if Ext.L10N.CreateTranslatedStringHandle then
                    pcall(Ext.L10N.CreateTranslatedStringHandle, srcHandle, text)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, srcHandle, text)
                end
            end
        end
    end
    return registered
end

local function applyUIHandles()
    if not epipStrings.ui_handles or not (Ext and Ext.L10N) then return end
    for handle, fallbackText in pairs(epipStrings.ui_handles) do
        local text = getTranslated(handle, "")
        if text ~= "" then
            if Ext.L10N.CreateTranslatedStringHandle then
                pcall(Ext.L10N.CreateTranslatedStringHandle, handle, text)
            end
            if Ext.L10N.CreateTranslatedString then
                pcall(Ext.L10N.CreateTranslatedString, handle, text)
            end
        end
    end
end

local function syncStatuses()
    applyUIHandles()
    if not registerKeyedL10N() or not strings.statuses then return end
    local getStat = (Ext.Stats and Ext.Stats.Get) or Ext.GetStat
    local syncStat = Ext.Stats and Ext.Stats.Sync
    if not getStat then return end
    for statusId, info in pairs(strings.statuses) do
        local nameKey, _, descKey = info[1], info[2], info[3]
        local ok, stat = pcall(getStat, statusId)
        if ok and stat then
            if nameKey and nameKey ~= "" and (not stat.DisplayName or stat.DisplayName == "") then
                pcall(function() stat.DisplayName = nameKey end)
            end
            if descKey and descKey ~= "" and (not stat.Description or stat.Description == "") then
                pcall(function() stat.Description = descKey end)
            end
            if syncStat then
                pcall(syncStat, statusId, false)
            end
        end
    end
end

local function applyEpipTranslations()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    if not epipStrings.epip_json then return end

    local epip = Mods and Mods.EpipEncounters
    local textLib = epip and epip.Text
    local curLang = nil
    if textLib and textLib.GetCurrentLanguage then
        local okLang, lang = pcall(textLib.GetCurrentLanguage)
        if okLang and type(lang) == "string" and lang ~= "" then
            curLang = lang
        end
    end
    if curLang and curLang ~= "Chinese" and curLang ~= "Simplified Chinese" then
        return
    end
    local targetLang = curLang or "Chinese"

    if textLib and targetLang == "Chinese" and textLib.LoadLocalization then
        pcall(textLib.LoadLocalization, "Chinese", EPIP_SC_JSON)
    end

    for handle, cnText in pairs(epipStrings.epip_json) do
        if type(cnText) == "string" and cnText ~= "" then
            if textLib and textLib.SetTranslatedStringTranslation then
                pcall(textLib.SetTranslatedStringTranslation, handle, targetLang, cnText)
            end
            if Ext and Ext.L10N then
                if Ext.L10N.CreateTranslatedStringHandle then
                    pcall(Ext.L10N.CreateTranslatedStringHandle, handle, cnText)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, handle, cnText)
                end
            end
        end
    end

    if epipStrings.epip_string_keys and Ext and Ext.L10N then
        for key, handle in pairs(epipStrings.epip_string_keys) do
            local cnText = epipStrings.epip_json[handle]
            if cnText and cnText ~= "" then
                if Ext.L10N.CreateTranslatedStringKey then
                    pcall(Ext.L10N.CreateTranslatedStringKey, key, handle)
                end
                if Ext.L10N.CreateTranslatedString then
                    pcall(Ext.L10N.CreateTranslatedString, key, cnText)
                end
            end
        end
    end
end

local function patchStatusTooltip(_, status, data)
    if not status or not data or not strings.statuses then return end
    local sid = nil
    pcall(function() sid = status.StatusId end)
    local info = sid and strings.statuses[sid]
    if not info then return end
    local nameHandle, descHandle = info[2], info[4]
    if nameHandle and nameHandle ~= "" then
        local nameEl = data.GetElement and data:GetElement("StatusName")
        if nameEl and not hasChinese(nameEl.Label) then
            local cnName = getTranslated(nameHandle, "")
            if cnName ~= "" then
                nameEl.Label = cnName
            end
        end
    end
    if descHandle and descHandle ~= "" then
        local descEl = data.GetElement and data:GetElement("StatusDescription")
        if descEl and not hasChinese(descEl.Label) then
            local cnDesc = getTranslated(descHandle, "")
            if cnDesc ~= "" and not string.find(cnDesc, "%[%d+%%?%]") then
                descEl.Label = cnDesc
            end
        end
    end
end

Ext.RegisterListener("StatsLoaded", syncStatuses)

local tooltipRegistered = false
Ext.RegisterListener("SessionLoaded", function()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    syncStatuses()
    applyEpipTranslations()
    if tooltipRegistered then return end
    local epip = Mods and Mods.EpipEncounters
    local tooltip = (epip and epip.Game and epip.Game.Tooltip) or (Game and Game.Tooltip)
    if tooltip and tooltip.RegisterListener then
        tooltip.RegisterListener("Status", nil, patchStatusTooltip)
        tooltipRegistered = true
    end
end)
'''


def main():
    epip_core = json.loads(EPIP_CORE_PATH.read_text(encoding="utf-8"))

    # 1. Load existing EEChineseLocalization chinese.xml
    xml_root = XML.parse(EE_XML_PATH).getroot()
    localized = {c.attrib["contentuid"]: (c.text or "") for c in xml_root.findall("content")}

    # 2. Add/update 53 non-empty Epip Core LSB entries and 54 Core AMER_UI_* hover tooltip handles into chinese.xml
    epip_lsb_keys = {}
    for entry in epip_core["lsb"]:
        key, text = entry["key"], entry["zh"]
        if not text:
            continue
        handle = "h" + str(uuid5(ADDON_ID, f"epip_lsb/{key}")).replace("-", "g")
        localized[handle] = text
        epip_lsb_keys[key] = [handle, ""]

    core_ui_handles = {}
    for section in ("core_ui_handles", "rune_handles", "gem_handles", "artifact_desc_handles", "epip_item_handles"):
        for handle, text in epip_core.get(section, {}).items():
            if text:
                core_ui_handles[handle] = text
                localized[handle] = text

    new_xml = XML.Element("contentList")
    for handle, text in sorted(localized.items()):
        XML.SubElement(new_xml, "content", contentuid=handle).text = text
    EE_XML_PATH.write_bytes(xml_bytes(new_xml))

    # 3. Rebuild EEChineseLocalization Translations.lua (all existing EE LSB keys + 53 Epip Core LSB keys + statuses)
    existing_lua_text = EE_TRANSLATIONS_LUA.read_text(encoding="utf-8")
    # Extract existing statuses block cleanly via lupa if available, or rebuild keys + parse statuses
    sys.path.insert(0, r"E:\dos2mod\tools\tests\workbench_deps")
    from lupa import lua54
    lua = lua54.LuaRuntime(unpack_returned_tuples=True)
    existing_tbl = lua.execute(existing_lua_text)

    merged_keys = {}
    if existing_tbl["keys"] is not None:
        for k, v in existing_tbl["keys"].items():
            merged_keys[str(k)] = [str(v[1] or ""), str(v[2] or "")]
    # Also ensure every LSB in EEChineseLocalization is present
    for lp in sorted(MOD.rglob("*.lsb")):
        for k, (_, h) in lsb_localization(lp):
            if k not in merged_keys:
                merged_keys[k] = [h, ""]
    # Add/overwrite the 53 Epip Core LSB keys
    merged_keys.update(epip_lsb_keys)

    existing_statuses = {}
    if existing_tbl["statuses"] is not None:
        for sid, v in existing_tbl["statuses"].items():
            existing_statuses[str(sid)] = [
                str(v[1] or ""), str(v[2] or ""), str(v[3] or ""), str(v[4] or "")
            ]

    lua_data = {
        "keys": dict(sorted(merged_keys.items())),
        "statuses": dict(sorted(existing_statuses.items())),
    }
    EE_TRANSLATIONS_LUA.write_bytes(("return " + lua_literal(lua_data) + "\n").encode("utf-8"))

    # 4. Write EpipTranslations.lua (UTF-8 no BOM)
    epip_lua_data = {
        "epip_json": dict(sorted(epip_core["epip_json"].items())),
        "epip_string_keys": dict(sorted(epip_core["epip_string_keys"].items())),
        "core_osi_ui": dict(sorted(epip_core["core_osi_ui"].items())),
        "ui_handles": dict(sorted(core_ui_handles.items())),
    }
    EE_EPIP_LUA.write_bytes(("return " + lua_literal(epip_lua_data) + "\n").encode("utf-8"))

    # 5. Write BootstrapServer.lua and BootstrapClient.lua (UTF-8 no BOM)
    EE_BOOTSTRAP_SERVER.write_bytes(BOOTSTRAP_SERVER_CODE.encode("utf-8"))
    EE_BOOTSTRAP_CLIENT.write_bytes(BOOTSTRAP_CLIENT_CODE.encode("utf-8"))

    print(
        f"Synced EEChineseLocalization: xml={len(localized)}, "
        f"keys={len(merged_keys)} (+{len(epip_lsb_keys)} epip_lsb), "
        f"statuses={len(existing_statuses)}, "
        f"epip_json={len(epip_lua_data['epip_json'])}, "
        f"core_osi_ui={len(epip_lua_data['core_osi_ui'])}, "
        f"ui_handles={len(epip_lua_data['ui_handles'])}"
    )


if __name__ == "__main__":
    main()
