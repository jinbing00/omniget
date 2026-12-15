from pathlib import Path
import json
import re

ROOT = Path(".")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def write(path: str, text: str) -> None:
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def remove_once(text: str, old: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected 1 occurrence, found {n}")
    return text.replace(old, "", 1)


# tauri.conf.json
p = json.loads(read("src-tauri/tauri.conf.json"))
p.get("plugins", {}).pop("updater", None)
p.setdefault("bundle", {})["createUpdaterArtifacts"] = False
write("src-tauri/tauri.conf.json", json.dumps(p, indent=2, ensure_ascii=False) + "\n")

# Cargo.toml
t = read("src-tauri/Cargo.toml")
t = re.sub(r"(?m)^tauri-plugin-updater\s*=.*\n", "", t)
write("src-tauri/Cargo.toml", t)

# lib.rs
t = read("src-tauri/src/lib.rs")
t = remove_once(t, "        .plugin(tauri_plugin_updater::Builder::new().build())\n", "lib.rs updater init")
write("src-tauri/src/lib.rs", t)

# capabilities
p = json.loads(read("src-tauri/capabilities/default.json"))
p["permissions"] = [x for x in p.get("permissions", []) if x != "updater:default"]
write("src-tauri/capabilities/default.json", json.dumps(p, indent=2, ensure_ascii=False) + "\n")

# package.json
p = json.loads(read("package.json"))
p.get("dependencies", {}).pop("@tauri-apps/plugin-updater", None)
write("package.json", json.dumps(p, indent=2, ensure_ascii=False) + "\n")

# changelog store
t = read("src/lib/stores/changelog-store.svelte.ts")
t = re.sub(
    r"\nexport function storeChangelogForUpdate\(body: string, version: string\): void \{\n"
    r"  localStorage\.setItem\(CHANGELOG_BODY_KEY, JSON\.stringify\(\{ body, version \}\)\);\n"
    r"\}\n",
    "",
    t,
)
if "storeChangelogForUpdate" in t:
    raise RuntimeError("changelog-store still contains storeChangelogForUpdate")
write("src/lib/stores/changelog-store.svelte.ts", t)

# layout
t = read("src/routes/+layout.svelte")
t = remove_once(
    t,
    '  import {\n'
    '    refreshUpdateInfo,\n'
    '    getUpdateInfo,\n'
    '    isUpdateDismissed,\n'
    '    dismissUpdate,\n'
    '    getIsUpdating,\n'
    '    performUpdate,\n'
    '  } from "$lib/stores/update-store.svelte";\n',
    "layout imports",
)
t = remove_once(
    t,
    "  let updateInfo = $derived(getUpdateInfo());\n"
    "  let updateDismissed = $derived(isUpdateDismissed());\n"
    "  let isUpdating = $derived(getIsUpdating());\n\n",
    "layout derived",
)
t = remove_once(t, "    refreshUpdateInfo();\n", "layout refresh")
start = t.index('    {#if updateInfo.available && !updateDismissed}\n')
end = t.index('    {#if ytdlpMissing && !ytdlpDismissed}\n', start)
t = t[:start] + t[end:]
start = t.index("  .global-update-banner {\n")
end = t.index("  .ytdlp-banner {\n", start)
t = t[:start] + t[end:]
if re.search(r"updateInfo|updateDismissed|isUpdating|refreshUpdateInfo|performUpdate|dismissUpdate|global-update-", t):
    raise RuntimeError("layout still contains update references")
write("src/routes/+layout.svelte", t)

# settings
t = read("src/routes/settings/+page.svelte")
t = remove_once(
    t,
    '  import { getUpdateInfo, getIsUpdating, performUpdate } from "$lib/stores/update-store.svelte";\n',
    "settings import",
)
t = remove_once(t, "  let updateInfo = $derived(getUpdateInfo());\n", "settings updateInfo")
t = remove_once(t, "  let updating = $derived(getIsUpdating());\n", "settings updating")
t = remove_once(
    t,
    "  async function handleUpdate() {\n    await performUpdate();\n  }\n\n",
    "settings handleUpdate",
)
start = t.index("    {#if updateInfo.available}\n")
end = t.index('    <div class="settings-mac-body">\n', start)
t = t[:start] + t[end:]
if re.search(r"updateInfo|\bupdating\b|handleUpdate|performUpdate|getIsUpdating|getUpdateInfo", t):
    raise RuntimeError("settings still contains update references")
write("src/routes/settings/+page.svelte", t)

# sidebar
t = read("src/components/shell/AppSidebar.svelte")
t = remove_once(
    t,
    '  import { getUpdateInfo } from "$lib/stores/update-store.svelte";\n',
    "sidebar import",
)
t = remove_once(t, "  let updateInfo = $derived(getUpdateInfo());\n", "sidebar derived")
t = remove_once(
    t,
    '    {:else if item.href === "/settings" && updateInfo.available}\n'
    '      <span class="mac-nav-badge live update-badge">UPDATE</span>\n',
    "sidebar badge",
)
if "updateInfo" in t or "UPDATE" in t:
    raise RuntimeError("sidebar still contains update references")
write("src/components/shell/AppSidebar.svelte", t)

# Cargo.lock
t = read("src-tauri/Cargo.lock")
t = re.sub(r'(?m)^ "tauri-plugin-updater",\n', "", t)
t, n = re.subn(
    r'\n\[\[package\]\]\nname = "tauri-plugin-updater"\n.*?(?=\n\[\[package\]\]|\Z)',
    "",
    t,
    flags=re.S,
)
if n != 1:
    raise RuntimeError(f"Cargo.lock updater package blocks removed: {n}")
if "tauri-plugin-updater" in t:
    raise RuntimeError("Cargo.lock still contains tauri-plugin-updater")
write("src-tauri/Cargo.lock", t)

# Android app entry points
t = read("android-native/android/app/src/main/kotlin/com/openselena/libreget/app/LibreGetApp.kt")
t = remove_once(t, "import com.openselena.libreget.app.ui.settings.UpdateSheet\n", "Android UpdateSheet import")
t = remove_once(t, "      AppReleaseManager.checkUpdate(context, manual = false)\n", "Android auto update check")
t = remove_once(t, "      val updateState by AppReleaseManager.update.collectAsState()\n", "Android update state")
t = remove_once(t, "      val updateVisible by AppReleaseManager.promptVisible.collectAsState()\n", "Android update visible")
t = remove_once(
    t,
    "      UpdateSheet(\n"
    "        visible = updateVisible,\n"
    "        state = updateState,\n"
    "        onDismiss = { AppReleaseManager.dismissPrompt() },\n"
    "      )\n",
    "Android UpdateSheet call",
)
t = t.replace("visible = ready && announcement != null && !updateVisible", "visible = ready && announcement != null")
t = t.replace("isPresented = runtimeNotice != null && !updateVisible && announcement == null", "isPresented = runtimeNotice != null && announcement == null")
if "UpdateSheet" in t or "updateVisible" in t or "checkUpdate" in t:
    raise RuntimeError("LibreGetApp.kt still contains update references")
write("android-native/android/app/src/main/kotlin/com/openselena/libreget/app/LibreGetApp.kt", t)

t = read("android-native/android/app/src/main/kotlin/com/openselena/libreget/app/ui/settings/SettingsScreens.kt")
t = remove_once(t, "import com.openselena.libreget.app.core.UpdateState\n", "Android UpdateState import")
t = remove_once(t, "  val updateState by AppReleaseManager.update.collectAsState()\n", "Android settings update state")
start = t.index("        val updateValue = when (val u = updateState) {\n")
end = t.index("        GroupedRow(str(R.string.set_terms)", start)
t = t[:start] + t[end:]
if "UpdateState" in t or "checkUpdate" in t or "set_check_updates" in t:
    raise RuntimeError("SettingsScreens.kt still contains update references")
write("android-native/android/app/src/main/kotlin/com/openselena/libreget/app/ui/settings/SettingsScreens.kt", t)

# delete update-only files
for path in [
    "src/lib/updater.ts",
    "src/lib/stores/update-store.svelte.ts",
    "src/lib/stores/update-store.test.ts",
    "android-native/android/app/src/main/kotlin/com/openselena/libreget/app/ui/settings/UpdateSheet.kt",
]:
    p = ROOT / path
    if p.exists():
        p.unlink()

print("no-updater transformation complete")
