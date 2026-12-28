"""Install the FastCord locales in the pinned, branded source tree before building."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent

def edit(path, old, new):
    p = Path(path)
    text = p.read_text()
    assert text.count(old) == 1, (path, old)
    p.write_text(text.replace(old, new))


# Retain the identity and profile path of the existing Windows build.
service = '"io.github.Dannfdezz.CuelloCord"'
for file in ("crates/yapfast-discord/src/token.rs", "crates/yapfast-core/src/session/store.rs"):
    assert f'const SERVICE: &str = {service};' in Path(file).read_text()
assert f'const APP_ID: &str = {service};' in Path("src/main.rs").read_text()
assert 'ProjectDirs::from("io.github", "yapfast", "Yapfast")' in Path("crates/yapfast-core/src/lib.rs").read_text()

core = "crates/yapfast-core/src/i18n.rs"
# Keep the stable language codes of the upstream UI. Add Portuguese (Portugal)
# alongside Brazilian Portuguese and distinguish both in system-locale detection.
import re

additional = {
    "es-ES": ("Spanish (Spain)", "one-other"),
    "es-419": ("Spanish (Latin America)", "one-other"),
    "pt-BR": ("Portuguese (Brazil)", "zero-one-other"),
    "pt-PT": ("Portuguese (Portugal)", "one-other"),
    "it": ("Italian", "one-other"),
    "nl": ("Dutch", "one-other"),
    "sv-SE": ("Swedish", "one-other"),
    "tr": ("Turkish", "one-other"),
    "zh-CN": ("Simplified Chinese", "one"),
    "zh-TW": ("Traditional Chinese", "one"),
    "ja": ("Japanese", "one"),
    "ko": ("Korean", "one"),
}
edit(core, "const COUNT: usize = 33;", "const COUNT: usize = 34;")
for array in ["codes", "Language::ALL"]:
    edit(core, f"assert_eq!({array}.len(), 33);", f"assert_eq!({array}.len(), COUNT);")
edit(core, '    locale!("ro",', '    locale!("pt-PT", "Português (Portugal)", "Portuguese (Portugal)", OneOther, DayMonthYear),\n    locale!("ro",')
edit(core, '            "pt" => "pt-BR",', '            "pt" if has("pt") => "pt-PT",\n            "pt" => "pt-BR",')
edit(core, 'code("pt-PT"), Some("pt-BR")', 'code("pt-PT"), Some("pt-PT")')
edit(core, '"es-ES", "Español",', '"es-ES", "Español (España)",')
edit(core, '"zh-CN", "中文",', '"zh-CN", "简体中文",')
rs = Path(core).read_text()
for code in additional:
    # Native display names can contain parentheses.
    pattern = r'(locale!\(\s*"' + re.escape(code) + r'",\s*"[^"]+",\s*"[^"]+",\s*\w+,\s*\w+)\s*\)'
    rs, count = re.subn(pattern, r'\1, translated)', rs)
    assert count == 1, code
Path(core).write_text(rs)
offered = ["en-US", "en-GB", "be", "zh-CN", "zh-TW", "nl", "fr", "de", "it", "ja", "ko",
           "pl", "pt-BR", "pt-PT", "ru", "es-ES", "es-419", "sv-SE", "tr", "uk"]
edit(core, '["en-US", "en-GB", "be", "fr", "de", "pl", "ru", "uk"]',
     '[' + ', '.join(f'"{item}"' for item in offered) + ']')
edit(core, 'assert!(!Language::from_code("es-ES").unwrap().is_offered());',
     'assert!(Language::from_code("es-ES").unwrap().is_offered());')
edit(core, 'tr_in(Language::from_code("es-ES").unwrap(), "Activity"),',
     'tr_in(Language::from_code("fi").unwrap(), "Activity"),')
layout = "crates/yapfast-iced/src/layout.rs"
edit(layout, 'self.interface_language\n            .as_deref()',
     'self.interface_language\n            .as_deref()\n            .or(Some("es-ES"))')
edit(layout, 'if self.interface_language.is_none() {',
     'if self.interface_language.as_deref() == Some("system") {')
edit("crates/yapfast-iced/src/settings/pages/mod.rs",
     'let chosen = match place.checked_sub(1) {\n                    None => None,',
     'let chosen = match place.checked_sub(1) {\n                    None => Some("system"),')

# Keep upstream translations and use supplemental files for untranslated keys.
# Match the actual English source keys after the branding pass.
edit("scripts/i18n", 'LANGUAGES = {', 'LANGUAGES = {\n' + ''.join(
    f'    "{code}": ("{name}", "{rule}"),\n' for code, (name, rule) in additional.items()).rstrip())
m = runpy.run_path("scripts/i18n")
texts = m["collect"]()
assert len(texts) == 2561
assert set(m["LANGUAGES"]) | {"en-US", "en-GB"} == set(offered)
for code, (name, rule) in m["LANGUAGES"].items():
    target = m["TRANSLATIONS"] / code / "LC_MESSAGES/yapfast-ui.po"
    entries, _ = m["parse_po"](target)
    supplemental = here / (code + ".po")
    if code == "es-419":
        supplemental = here / "es-ES.po"
    if supplemental.exists():
        extra, _ = m["parse_po"](supplemental)
        entries.update(extra)
    out = [m["header_for"](code, name, rule)]
    nforms = m["PLURALS"][rule][1]
    for key, (plural, files) in sorted(texts.items(), key=m["sort_key"]):
        context, source = key
        original = (context, source.replace("FastCord", "Yapfast"))
        forms = {}
        for i, t in entries[original]["forms"].items():
            t = t.replace("Yapfast", "FastCord")
            if code == "es-419":
                for old, new in [("ordenador", "equipo"), ("Ordenador", "Equipo"),
                                  ("ratón", "mouse"), ("móvil", "celular"),
                                  ("vídeo", "video"), ("Vídeo", "Video"),
                                  ("Pulsa ", "Presiona "), ("pulsa ", "presiona "),
                                  ("altavoces", "parlantes"), (" Intro ", " Enter ")]:
                    t = t.replace(old, new)
            forms[i] = t
        if code != "be":
            assert all(forms.get(i) for i in range(nforms if plural else 1)), (code, key)
        m["write_entry"](out, key, plural, files, forms, nforms)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(out))
m["write_pot"](texts)
assert not m["check"](texts)

p = Path("scripts/package-windows.py")
s = p.read_text().replace('f"Yapfast-{version}', 'f"FastCord-{version}')
i = s.index('        (package / "README.txt").write_text(')
j = s.index('        (package / "FastCord.cmd").write_text(', i)
guide = """FastCord para Windows 10 y 11 de 64 bits

Cierra CuelloCord o cualquier versión anterior, también en la bandeja del sistema.
Extrae el ZIP completo en una carpeta y abre FastCord.exe. Mantén juntos los archivos.
FastCord utiliza el mismo perfil de Windows que CuelloCord. Mantén la misma cuenta
de Windows y la misma carpeta de datos. No cierres sesión antes de actualizar.
Si Discord ha invalidado la sesión, tendrás que iniciar sesión de nuevo.
Comparte únicamente el ZIP de distribución. Nunca envíes tus datos de usuario.

Puedes cambiar el idioma en Ajustes de usuario > Idioma y hora.
Change the language under User Settings > Language & Time.
Some translations are machine-assisted. Missing strings appear in English.
StreamStretch estira las transmisiones estrechas al ancho del reproductor.
Para desactivarlo, inicia la aplicación con YAPFAST_STRETCH_STREAMS=0.
Si se cierra al arrancar, FastCord.cmd permite leer el error en la consola.

Basado en Yapfast, bajo la licencia GNU GPL v3 o posterior.
Consulta LICENSE.txt, SOURCE.txt y la carpeta de licencias de terceros.
"""
s = s[:i] + '        (package / "README.txt").write_text(' + repr(guide) + ', encoding="utf-8")\n' + s[j:]
s = s.replace("FastCord exited with an error.", "FastCord se ha cerrado con un error.")
compile(s, str(p), "exec")
p.write_text(s)

# Experimental VPN compatibility: keep the fast initial retry, but allow
# delayed UDP discovery responses on tunneled networks. Applies to voice
# and Go Live through the shared connection implementation.
voice = "crates/yapfast-discord/src/voice_connection.rs"
edit(voice, """/// with the same five-second limit for a silent server.
const DISCOVERY_WAITS: [Duration; 5] = [
    Duration::from_millis(250),
    Duration::from_millis(1_000),
    Duration::from_millis(1_250),
    Duration::from_millis(1_250),
    Duration::from_millis(1_250),
];""", """/// with a fifteen-second limit for a silent server.
const DISCOVERY_WAITS: [Duration; 8] = [
    Duration::from_millis(250),
    Duration::from_millis(1_000),
    Duration::from_millis(1_250),
    Duration::from_millis(1_250),
    Duration::from_millis(1_250),
    Duration::from_secs(3),
    Duration::from_secs(3),
    Duration::from_secs(4),
];""")
edit(voice, """DISCOVERY_WAITS.iter().sum::<Duration>(),
            Duration::from_secs(5)""", """DISCOVERY_WAITS.iter().sum::<Duration>(),
            Duration::from_secs(15)""")


# Windows renames the upstream executable to FastCord.exe when packaging.
# Recognise the branded executable so protocol refresh and restoration keep
# working after an update, without overwriting the user's previous handler.
edit("src/protocol.rs", 'command.contains("yapfast.exe") && command.contains("%1")',
     '(command.contains("yapfast.exe") || command.contains("fastcord.exe")) && command.contains("%1")')
# The branding pass renames Yapfast in these test lines to FastCord but keeps
# the lower-case program name, so match that after it has run.
edit("src/protocol.rs", '            assert!(is_ours(r#""C:\\Apps\\FastCord\\yapfast.exe" "%1""#));',
     '            assert!(is_ours(r#""C:\\Apps\\FastCord\\yapfast.exe" "%1""#));\n            assert!(is_ours(r#""C:\\Apps\\FastCord\\FastCord.exe" --open-link "%1""#));')
