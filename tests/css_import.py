from pathlib import Path
import sys

def source():
    module = Path("crates/yapfast-core/src/themes/css_import.rs").read_text()
    remote = Path("crates/yapfast-iced/src/theme_remote.rs").read_text()
    settings = Path("crates/yapfast-iced/src/settings/theme_marketplace.rs").read_text()
    assert "check::check(&files, check::Strictness::Install)" in module
    assert "obj.remove(\"license\")" in module
    assert "latest_source_url" in remote and 'api.betterdiscord.app/v3/store/' in remote
    assert 'Some("theme")' in remote and 'Solo se pueden importar temas, no plugins.' in remote
    assert "theme_remote::local_theme(runtime, path)" in settings
    assert "theme_remote::fetch_css(runtime, source)" in settings
    assert "Review::new(fetched, previews)" in settings
    parser = module.split("\nuse super::{check, creator, install::Fetched};", 1)[0]
    return "mod css_import_regression {\n" + parser + "\n}\n"

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(source())
