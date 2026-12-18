"""Apply FastCord-specific desktop changes after the upstream catalog check."""
from pathlib import Path
import re

def change(name, old, new, n=1):
    p=Path(name)
    s=p.read_text()
    assert s.count(old)==n,(name,old,s.count(old))
    p.write_text(s.replace(old,new))

root="crates/yapfast-iced/src/"
update="src/update.rs"
installer="src/update/install.rs"
signature="src/update/signature.rs"
repo="Dannfdezz/fastcord"
for url in ["https://api.github.com/repos/", "https://github.com/"]:
    p=Path(update)
    p.write_text(p.read_text().replace(url+"yapfast/yapfast/releases",url+repo+"/releases"))
change(update,'        draft: bool,','        draft: bool,\n        #[serde(default)]\n        prerelease: bool,')
change(update,'.filter(|release| !release.draft)', '''.filter(|release| !release.draft && !release.prerelease)
        .filter(|release| {
            let Some(tag) = release.tag_name.strip_prefix('v') else { return false; };
            tag.len() < 48 && tag.split('.').count() == 3 &&
                tag.split('.').all(|part| !part.is_empty() && part.bytes().all(|b| b.is_ascii_digit()))
        })''')
change(update,'                    .map(|asset| Asset {','''                    .filter(|asset| asset.browser_download_url == format!("{PAGES}download/{}/{}", page_tag, asset.name))
                    .map(|asset| Asset {''')
change(update,'            Some(Release {','            let page_tag = release.tag_name.clone();\n            Some(Release {')
change(installer,'!program.with_file_name("unins000.exe").is_file()', '!program.with_file_name("unins000.exe").is_file() && !program.with_file_name("FastCord.cmd").is_file()')
change(installer,'folder.join("unins000.exe").is_file()', 'folder.join("unins000.exe").is_file() || folder.join("FastCord.cmd").is_file()')
change(installer,'    let (installer, program, log) =','    let directory = quoted(program.parent()?)?;\n    let (installer, program, log) =')
change(installer,'/NORESTART /CLOSEAPPLICATIONS /MERGETASKS=\\"!startonsignin\\" {log_switch}', '/NORESTART /NOCLOSEAPPLICATIONS /DIR={directory} {log_switch}')
# Hide the progress window only for in-app updates. Manual setup stays interactive.
change(installer, '/SILENT /SUPPRESSMSGBOXES', '/VERYSILENT /SUPPRESSMSGBOXES', 2)
change(installer, r'/CLOSEAPPLICATIONS /MERGETASKS=\"!startonsignin\" /LOG=',
       r'/NOCLOSEAPPLICATIONS /DIR=\"C:\\Users\\Jörg Müller\\AppData\\Local\\Programs\\FastCord\" /LOG=')
assert '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NOCLOSEAPPLICATIONS /DIR={directory}' in Path(installer).read_text()
change(installer,'    signature::verify(&signature::KEYS, sums.as_bytes(), &signed, release)?;', '''    // A public key committed separately from the release, never taken from its assets.
    let key_url = format!("https://raw.githubusercontent.com/Dannfdezz/fastcord/main/updates/keys/{}.pub", release.tag);
    let public = fetch_small(client, &key_url, 4096).await?;
    signature::verify_fastcord(&public, sums.as_bytes(), &signed, release)?;''')
change(signature,'format!("yapfast {tag} SHA256SUMS.txt")','format!("FastCord {tag} SHA256SUMS.txt")')
change(signature,'#[cfg(test)]\nmod tests {','''pub fn verify_fastcord(public: &str, data: &[u8], signed: &str, release: &Release) -> Result<(), String> {
    let bad = || tr("The release's signature doesn't check out, so nothing was installed.").to_owned();
    let key = PublicKey::decode(public).map_err(|_| bad())?;
    let signature = Signature::decode(signed).map_err(|_| bad())?;
    key.verify(data, &signature, false).map_err(|_| bad())?;
    if signature.trusted_comment() != comment(&release.tag) { return Err(bad()); }
    Ok(())
}

#[cfg(test)]
mod tests {''')
change(installer,'    let actual = download(client, &asset.url, &part, asset.size, &progress).await?;', '''    if asset.size == 0 || asset.size > 512 * 1024 * 1024 { return Err(tr(UNSIGNED).into()); }
    let actual = download(client, &asset.url, &part, asset.size, &progress).await?;''')
change(installer,'    let mut hasher = Sha256::new();','    let mut remaining = expected_size;\n    let mut hasher = Sha256::new();')
change(installer,'        hasher.update(&chunk);','        remaining = remaining.checked_sub(chunk.len() as u64).ok_or_else(|| tr(UNSIGNED).to_owned())?;\n        hasher.update(&chunk);')
# Default to notifications only. Keep the optional automatic install preference
# independent of the legacy nightly opt-in. Never install an experimental build.
change(root+'layout.rs','    pub check_for_updates: bool,\n    pub update_nightlies: bool,','    pub fastcord_checks_disabled: bool,\n    pub fastcord_auto_install: bool,')
change(root+'settings/pages/mod.rs','prefs.check_for_updates = on;\n                cx.keep("check_for_updates", on);','prefs.fastcord_checks_disabled = !on;\n                cx.keep("fastcord_checks_disabled", !on);')
change(root+'settings/pages/mod.rs','prefs.update_nightlies = on;\n                cx.keep("update_nightlies", on);','prefs.fastcord_auto_install = on;\n                cx.keep("fastcord_auto_install", on);')
for fn in ['shell.rs','app/subscription.rs','settings/updates.rs','updates.rs']:
    p=Path(root+fn)
    p.write_text(re.sub(r'((?:self\.layout\.|app\.layout\.)?prefs)\.check_for_updates', r'!\1.fastcord_checks_disabled',p.read_text()))
change(root+'updates.rs','nightlies: prefs.update_nightlies,','nightlies: false,')
change(root+'updates.rs','        announce_update(app, updates.offered(&choices));','''        let shown = updates.shown(&choices);
        if app.layout.prefs.fastcord_auto_install && !app.layout.prefs.fastcord_checks_disabled
            && shown.status == UpdateStatus::Available && shown.can_install
            && !app.client.state().voice.active() && !updates.installing() {
            updates.install(&choices);
        } else {
            announce_update(app, updates.offered(&choices));
        }''')
about=root+"settings/pages/about.rs"
p=Path(about)
s=p.read_text().replace('https://github.com/yapfast/yapfast','https://github.com/'+repo)
i=s.index('            .push(\n                self.switch(\n                    Key::Nightlies')
j=s.index('        let ink =',i)
s=s[:i]+'''            .push(
                form::setting(tr("Install updates automatically"))
                    .switch(theme, prefs.fastcord_auto_install,
                        (!prefs.fastcord_checks_disabled).then(|| pref(Pref::Nightlies(!prefs.fastcord_auto_install))))
                    .view(look),
            );
'''+s[j:]
s=s.replace('!prefs.check_for_updates','prefs.fastcord_checks_disabled').replace('prefs.check_for_updates','!prefs.fastcord_checks_disabled')
s=s.replace('link(tr("Website"), Icon::Logo, WEBSITE)', 'link(if yapfast_core::i18n::language().code().starts_with("es") { "Historial de versiones" } else { "Release history" }, Icon::Logo, "https://github.com/Dannfdezz/fastcord/releases")')
p.write_text(s)
change(root+'settings/mod.rs','Section::About => tr("About"),','Section::About => tr("Updates"),')
