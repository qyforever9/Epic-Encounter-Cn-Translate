local strings = Ext.Require("Translations.lua")
local LANG_HANDLE = "h67b98a09gd45eg4f51ga676gba51abe7a294"

local DERPY_OSI_OVERRIDES = {
    ["AMER_Ascension_Wither_MUTA_BasicAttackSIGotS"] = "在普通攻击时模拟了「饥渴之握」的效果。",
    ["AMER_KeywordStat_Elementalist_Feedback_LogText"] = "在[2]层下发动了元素使反应动作。",
    ["AMER_ExtendedStat_BasicAttackRecoverAP"] = "恢复了[1] AP。",
    ["AMER_Ascension_Adaptation_MUTA_FortifyOpenEyes"] = "消耗2层适应，使[1]的秘源再生延长1回合。",
}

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

local function syncStatuses()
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

local function applyDerpyOsiOverrides()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    if not (Osi and Osi.PROC_AMER_GEN_TSK_Add) then return end
    for key, cnText in pairs(DERPY_OSI_OVERRIDES) do
        pcall(Osi.PROC_AMER_GEN_TSK_Add, "EN", key, cnText)
    end
end

Ext.RegisterListener("StatsLoaded", syncStatuses)

local osiHooksRegistered = false
local function registerOsiHooks()
    if osiHooksRegistered then return end
    if Ext.Osiris and Ext.Osiris.RegisterListener then
        pcall(Ext.Osiris.RegisterListener, "GameStarted", 2, "after", applyDerpyOsiOverrides)
        pcall(Ext.Osiris.RegisterListener, "SavegameLoaded", 4, "after", applyDerpyOsiOverrides)
        pcall(Ext.Osiris.RegisterListener, "RegionStarted", 1, "after", applyDerpyOsiOverrides)
        osiHooksRegistered = true
    end
end
registerOsiHooks()

if Ext.Events and Ext.Events.GameStateChanged and Ext.Events.GameStateChanged.Subscribe then
    pcall(function()
        Ext.Events.GameStateChanged:Subscribe(function(e)
            if e and tostring(e.ToState) == "Running" then
                applyDerpyOsiOverrides()
            end
        end)
    end)
end

Ext.RegisterListener("SessionLoaded", function()
    if getTranslated(LANG_HANDLE, "") == "" then return end
    syncStatuses()
    registerOsiHooks()
end)
