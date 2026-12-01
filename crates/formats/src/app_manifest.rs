//! Typed read access to `steamapps/appmanifest_<appid>.acf`.
//!
//! Steam writes one such file per installed (or installing) app into each
//! library folder. The root key is `"AppState"`.

use std::path::{Path, PathBuf};

use crate::Error;
use crate::fields::{
    key_path, optional_number, optional_str, parse_number, required_number, required_str, section,
};
use crate::vdf::{self, Object, Value};

const ROOT: &str = "AppState";

/// The fields of an app manifest that Reborn needs to show and launch a game.
///
/// This is a read-only view: unknown fields are ignored. Code that rewrites
/// a manifest works on the [`vdf::Object`] directly, so no field gets lost.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AppManifest {
    /// `appid`.
    pub app_id: u32,
    /// `name`, the display name.
    pub name: Option<String>,
    /// `installdir`, the folder name below `steamapps/common/`.
    pub install_dir: String,
    /// `StateFlags`, a bit set describing the install state. `0` if absent.
    pub state_flags: u32,
    /// `SizeOnDisk` in bytes.
    pub size_on_disk: Option<u64>,
    /// `buildid` of the installed build.
    pub build_id: Option<u64>,
    /// `LastUpdated`, Unix timestamp in seconds.
    pub last_updated: Option<u64>,
    /// `LastPlayed`, Unix timestamp in seconds.
    pub last_played: Option<u64>,
    /// `InstalledDepots`: which manifest of each depot is installed.
    pub installed_depots: Vec<InstalledDepot>,
    /// `UserConfig` -> `language`: the language the official client keeps
    /// for the app (seen in real manifests, e.g. `"language" "english"`).
    /// `None` if absent or empty; manifests Reborn writes leave
    /// `UserConfig` empty.
    pub language: Option<String>,
}

impl AppManifest {
    /// `StateFlags` bit that marks an app as fully installed.
    ///
    /// Observed in real manifests (a fully installed app has `"StateFlags" "4"`)
    /// and used the same way by other tools that read Steam libraries, such
    /// as the `steamlocate` crate. Other bits are not interpreted yet.
    pub const STATE_FULLY_INSTALLED: u32 = 4;

    /// Parses the text of an `appmanifest_*.acf` file.
    pub fn parse(input: &str) -> Result<Self, Error> {
        Self::from_vdf(&vdf::parse(input)?)
    }

    /// Reads the manifest from an already parsed document.
    pub fn from_vdf(document: &Object) -> Result<Self, Error> {
        let state = section(document, "", ROOT)?;
        Ok(Self {
            app_id: required_number(state, ROOT, "appid")?,
            name: optional_str(state, ROOT, "name")?.map(str::to_owned),
            install_dir: required_str(state, ROOT, "installdir")?.to_owned(),
            state_flags: optional_number(state, ROOT, "StateFlags")?.unwrap_or(0),
            size_on_disk: optional_number(state, ROOT, "SizeOnDisk")?,
            build_id: optional_number(state, ROOT, "buildid")?,
            last_updated: optional_number(state, ROOT, "LastUpdated")?,
            last_played: optional_number(state, ROOT, "LastPlayed")?,
            installed_depots: read_installed_depots(state)?,
            language: read_language(state)?,
        })
    }

    /// Whether the [`STATE_FULLY_INSTALLED`](Self::STATE_FULLY_INSTALLED) bit is set.
    pub fn is_fully_installed(&self) -> bool {
        self.state_flags & Self::STATE_FULLY_INSTALLED != 0
    }
}

fn read_language(state: &Object) -> Result<Option<String>, Error> {
    let context = format!("{ROOT}/UserConfig");
    match state.get("UserConfig") {
        None => Ok(None),
        Some(Value::Object(config)) => Ok(optional_str(config, &context, "language")?
            .filter(|language| !language.is_empty())
            .map(str::to_owned)),
        Some(Value::String(_)) => Err(Error::WrongType {
            key: context,
            expected: "an object",
        }),
    }
}

/// Where the app manifest of the game a file belongs to lies.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GameManifestPath {
    /// `<library>/steamapps/appmanifest_<app_id>.acf`.
    pub manifest: PathBuf,
    /// The `<installdir>` folder the file lies in, to check against the
    /// manifest's [`AppManifest::install_dir`].
    pub install_dir: String,
}

/// For a file below `<library>/steamapps/common/<installdir>/`, such as a
/// game's executable, the path of the app manifest of `app_id` in the same
/// library and the `<installdir>` name; `None` for any other path. The
/// folder names `steamapps` and `common` are compared without regard to
/// ASCII case, as Windows does; the innermost such pair counts. Only the
/// path is looked at: the caller reads the file and checks that its
/// `appid` and `installdir` fit.
///
/// The layout is the one Reborn's own libraries use (`reborn_core`'s
/// `library` and `launch` modules) and that libraries of the official
/// client show.
pub fn manifest_path_for_game_file(file: &Path, app_id: u32) -> Option<GameManifestPath> {
    let named = |path: &Path, name: &str| {
        path.file_name()
            .and_then(|found| found.to_str())
            .is_some_and(|found| found.eq_ignore_ascii_case(name))
    };
    file.ancestors().find_map(|folder| {
        let common = folder.parent()?;
        let steamapps = common.parent()?;
        if !named(common, "common") || !named(steamapps, "steamapps") {
            return None;
        }
        Some(GameManifestPath {
            manifest: steamapps.join(format!("appmanifest_{app_id}.acf")),
            install_dir: folder.file_name()?.to_str()?.to_owned(),
        })
    })
}

/// Why [`game_language`] has no language.
#[derive(Clone, Debug, PartialEq, Eq, thiserror::Error)]
#[non_exhaustive]
pub enum GameLanguageError {
    /// The file does not lie below `steamapps/common/<installdir>/`.
    #[error("the game does not lie below steamapps/common")]
    NotInLibrary,
    /// The app manifest cannot be read.
    #[error("its app manifest cannot be read ({0})")]
    Unreadable(std::io::ErrorKind),
    /// The app manifest cannot be parsed.
    #[error("its app manifest cannot be parsed ({0})")]
    Invalid(Error),
    /// The manifest's `appid` is another app.
    #[error("the app manifest is for another app")]
    OtherApp,
    /// The game's folder is not the manifest's `installdir`.
    #[error("the game's folder is not the manifest's installdir")]
    OtherFolder,
    /// The manifest has no (or an empty) `UserConfig` -> `language`.
    #[error("the app manifest names no language")]
    NoLanguage,
}

/// The [`AppManifest::language`] of the game whose file (such as its
/// executable) is `game_file` and whose app is `app_id`: read from the
/// manifest [`manifest_path_for_game_file`] finds, whose `appid` must be
/// `app_id` and whose `installdir` must be the game's folder (compared
/// without regard to ASCII case, as Windows does).
pub fn game_language(game_file: &Path, app_id: u32) -> Result<String, GameLanguageError> {
    let location =
        manifest_path_for_game_file(game_file, app_id).ok_or(GameLanguageError::NotInLibrary)?;
    let text = std::fs::read_to_string(&location.manifest)
        .map_err(|error| GameLanguageError::Unreadable(error.kind()))?;
    let manifest = AppManifest::parse(&text).map_err(GameLanguageError::Invalid)?;
    if manifest.app_id != app_id {
        return Err(GameLanguageError::OtherApp);
    }
    if !manifest
        .install_dir
        .eq_ignore_ascii_case(&location.install_dir)
    {
        return Err(GameLanguageError::OtherFolder);
    }
    manifest.language.ok_or(GameLanguageError::NoLanguage)
}

fn read_installed_depots(state: &Object) -> Result<Vec<InstalledDepot>, Error> {
    let context = format!("{ROOT}/InstalledDepots");
    let Some(depots) = state.get("InstalledDepots") else {
        return Ok(Vec::new());
    };
    let Value::Object(depots) = depots else {
        return Err(Error::WrongType {
            key: context,
            expected: "an object",
        });
    };
    depots
        .iter()
        .map(|(depot_id, entry)| {
            let path = key_path(&context, depot_id);
            let depot_id = parse_number(depot_id, &path)?.ok_or_else(|| Error::InvalidNumber {
                key: path.clone(),
                value: depot_id.to_owned(),
            })?;
            let Value::Object(entry) = entry else {
                return Err(Error::WrongType {
                    key: path,
                    expected: "an object",
                });
            };
            Ok(InstalledDepot {
                depot_id,
                manifest_id: required_number(entry, &path, "manifest")?,
                size: optional_number(entry, &path, "size")?.unwrap_or(0),
            })
        })
        .collect()
}

/// One installed depot, as listed under `InstalledDepots`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InstalledDepot {
    /// Depot ID.
    pub depot_id: u32,
    /// Installed manifest ID.
    pub manifest_id: u64,
    /// Size on disk of this depot's files.
    pub size: u64,
}

/// Everything needed to write the `appmanifest_<appid>.acf` of a freshly
/// installed app.
///
/// Field order and values follow the files the official client writes
/// (checked against 18 real manifests, 2026-11-19): `Universe` 1,
/// `StateFlags` 4, `DownloadType` 1, `UpdateResult` 0, byte counters at
/// their final values. `LauncherPath` (path of `steam.exe`) and
/// `InstallScripts` are left out; Steam fills in what it needs.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct NewAppManifest {
    /// App ID.
    pub app_id: u32,
    /// Display name.
    pub name: String,
    /// Folder name below `steamapps/common`.
    pub install_dir: String,
    /// Installed build ID.
    pub build_id: u64,
    /// 64-bit SteamID of the owner.
    pub last_owner: u64,
    /// Total size on disk.
    pub size_on_disk: u64,
    /// Bytes downloaded from the CDN.
    pub download_size: u64,
    /// Install time, Unix seconds.
    pub last_updated: u64,
    /// Installed depots.
    pub installed_depots: Vec<InstalledDepot>,
}

impl NewAppManifest {
    /// Builds the KeyValues document (root `AppState`).
    pub fn to_vdf(&self) -> Object {
        let mut state = Object::new();
        let number = |value: u64| value.to_string();
        state.push("appid", self.app_id.to_string());
        state.push("Universe", "1");
        state.push("name", self.name.as_str());
        state.push("StateFlags", AppManifest::STATE_FULLY_INSTALLED.to_string());
        state.push("installdir", self.install_dir.as_str());
        state.push("LastUpdated", number(self.last_updated));
        state.push("LastPlayed", "0");
        state.push("SizeOnDisk", number(self.size_on_disk));
        state.push("StagingSize", "0");
        state.push("buildid", number(self.build_id));
        state.push("LastOwner", number(self.last_owner));
        state.push("DownloadType", "1");
        state.push("UpdateResult", "0");
        state.push("BytesToDownload", number(self.download_size));
        state.push("BytesDownloaded", number(self.download_size));
        state.push("BytesToStage", number(self.size_on_disk));
        state.push("BytesStaged", number(self.size_on_disk));
        state.push("TargetBuildID", number(self.build_id));
        state.push("AutoUpdateBehavior", "0");
        state.push("AllowOtherDownloadsWhileRunning", "0");
        state.push("ScheduledAutoUpdate", "0");

        let mut depots = Object::new();
        for depot in &self.installed_depots {
            let mut entry = Object::new();
            entry.push("manifest", number(depot.manifest_id));
            entry.push("size", number(depot.size));
            depots.push(depot.depot_id.to_string(), entry);
        }
        state.push("InstalledDepots", depots);
        state.push("UserConfig", Object::new());
        state.push("MountedConfig", Object::new());

        let mut document = Object::new();
        document.push(ROOT, state);
        document
    }

    /// The file content in Steam's layout.
    pub fn to_text(&self) -> String {
        vdf::write(&self.to_vdf())
    }

    /// Updates an existing appmanifest document in place after an install
    /// or update. Only the fields an install sets are changed; everything
    /// else (`LauncherPath`, `InstallScripts`, `UserConfig`, keys Reborn does
    /// not know, entries of other depots) is kept in its position. If the
    /// document has no `AppState`, it is replaced by [`Self::to_vdf`].
    pub fn apply_to(&self, document: &mut Object) {
        let Some(state) = document.get_object_mut(ROOT) else {
            *document = self.to_vdf();
            return;
        };
        let number = |value: u64| value.to_string();
        state.insert("name", self.name.as_str());
        state.insert("StateFlags", AppManifest::STATE_FULLY_INSTALLED.to_string());
        state.insert("installdir", self.install_dir.as_str());
        state.insert("LastUpdated", number(self.last_updated));
        state.insert("SizeOnDisk", number(self.size_on_disk));
        state.insert("StagingSize", "0");
        state.insert("buildid", number(self.build_id));
        state.insert("LastOwner", number(self.last_owner));
        state.insert("UpdateResult", "0");
        state.insert("BytesToDownload", number(self.download_size));
        state.insert("BytesDownloaded", number(self.download_size));
        state.insert("BytesToStage", number(self.size_on_disk));
        state.insert("BytesStaged", number(self.size_on_disk));
        state.insert("TargetBuildID", number(self.build_id));

        if state.get_object("InstalledDepots").is_none() {
            state.insert("InstalledDepots", Object::new());
        }
        if let Some(depots) = state.get_object_mut("InstalledDepots") {
            for depot in &self.installed_depots {
                let mut entry = Object::new();
                entry.push("manifest", number(depot.manifest_id));
                entry.push("size", number(depot.size));
                depots.insert(depot.depot_id.to_string(), entry);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> NewAppManifest {
        NewAppManifest {
            app_id: 480,
            name: "Spacewar".to_owned(),
            install_dir: "Spacewar".to_owned(),
            build_id: 3_538_192,
            last_owner: 76_561_190_000_000_000,
            size_on_disk: 1_900_000,
            download_size: 900_000,
            last_updated: 1_700_000_000,
            installed_depots: vec![InstalledDepot {
                depot_id: 481,
                manifest_id: 3_183_503_801_510_301_321,
                size: 1_900_000,
            }],
        }
    }

    #[test]
    fn written_manifest_reads_back() {
        let manifest = AppManifest::parse(&sample().to_text()).unwrap();
        assert_eq!(manifest.app_id, 480);
        assert_eq!(manifest.install_dir, "Spacewar");
        assert!(manifest.is_fully_installed());
        assert_eq!(manifest.build_id, Some(3_538_192));
        assert_eq!(manifest.size_on_disk, Some(1_900_000));
    }

    #[test]
    fn uses_the_official_key_order() {
        let document = sample().to_vdf();
        let state = document.get_object("AppState").unwrap();
        let keys: Vec<_> = state.iter().map(|(key, _)| key).collect();
        assert_eq!(
            keys,
            [
                "appid",
                "Universe",
                "name",
                "StateFlags",
                "installdir",
                "LastUpdated",
                "LastPlayed",
                "SizeOnDisk",
                "StagingSize",
                "buildid",
                "LastOwner",
                "DownloadType",
                "UpdateResult",
                "BytesToDownload",
                "BytesDownloaded",
                "BytesToStage",
                "BytesStaged",
                "TargetBuildID",
                "AutoUpdateBehavior",
                "AllowOtherDownloadsWhileRunning",
                "ScheduledAutoUpdate",
                "InstalledDepots",
                "UserConfig",
                "MountedConfig",
            ]
        );
        let depot = state
            .get_object("InstalledDepots")
            .and_then(|depots| depots.get_object("481"))
            .unwrap();
        assert_eq!(depot.get_str("manifest"), Some("3183503801510301321"));
    }

    #[test]
    fn reads_the_user_config_language() {
        let text = "\"AppState\"\n{\n\t\"appid\"\t\t\"480\"\n\t\"installdir\"\t\t\"Spacewar\"\n\t\"UserConfig\"\n\t{\n\t\t\"language\"\t\t\"german\"\n\t}\n}\n";
        let manifest = AppManifest::parse(text).unwrap();
        assert_eq!(manifest.language.as_deref(), Some("german"));
    }

    #[test]
    fn a_missing_or_empty_language_is_none() {
        let written = AppManifest::parse(&sample().to_text()).unwrap();
        assert_eq!(written.language, None, "Reborn writes an empty UserConfig");
        let none = "\"AppState\"\n{\n\t\"appid\"\t\t\"480\"\n\t\"installdir\"\t\t\"Spacewar\"\n}\n";
        assert_eq!(AppManifest::parse(none).unwrap().language, None);
        let empty = "\"AppState\"\n{\n\t\"appid\"\t\t\"480\"\n\t\"installdir\"\t\t\"Spacewar\"\n\t\"UserConfig\"\n\t{\n\t\t\"language\"\t\t\"\"\n\t}\n}\n";
        assert_eq!(AppManifest::parse(empty).unwrap().language, None);
        let wrong = "\"AppState\"\n{\n\t\"appid\"\t\t\"480\"\n\t\"installdir\"\t\t\"Spacewar\"\n\t\"UserConfig\"\t\t\"x\"\n}\n";
        assert!(matches!(
            AppManifest::parse(wrong),
            Err(Error::WrongType { .. })
        ));
    }

    #[test]
    fn finds_the_manifest_of_a_game_file() {
        let library = Path::new("lib");
        let file = library
            .join("SteamApps")
            .join("Common")
            .join("Spacewar")
            .join("bin")
            .join("game.exe");
        assert_eq!(
            manifest_path_for_game_file(&file, 480),
            Some(GameManifestPath {
                manifest: library.join("SteamApps").join("appmanifest_480.acf"),
                install_dir: "Spacewar".to_owned(),
            })
        );
        let folder = library.join("steamapps").join("common").join("Spacewar");
        assert_eq!(
            manifest_path_for_game_file(&folder, 480).map(|found| found.install_dir),
            Some("Spacewar".to_owned())
        );
    }

    #[test]
    fn game_language_reads_the_manifest_of_the_library() {
        let library =
            std::env::temp_dir().join(format!("reborn-formats-language-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&library);
        let game = library.join("steamapps").join("common").join("Spacewar");
        std::fs::create_dir_all(&game).unwrap();
        let exe = game.join("game.exe");
        assert_eq!(
            game_language(&exe, 480),
            Err(GameLanguageError::Unreadable(std::io::ErrorKind::NotFound))
        );
        let manifest = library.join("steamapps").join("appmanifest_480.acf");
        let text = "\"AppState\"\n{\n\t\"appid\"\t\t\"480\"\n\t\"installdir\"\t\t\"spacewar\"\n\t\"UserConfig\"\n\t{\n\t\t\"language\"\t\t\"german\"\n\t}\n}\n";
        std::fs::write(&manifest, text).unwrap();
        assert_eq!(game_language(&exe, 480), Ok("german".to_owned()));
        std::fs::write(&manifest, text.replace("480", "481")).unwrap();
        assert_eq!(game_language(&exe, 480), Err(GameLanguageError::OtherApp));
        std::fs::write(&manifest, text.replace("spacewar", "Other")).unwrap();
        assert_eq!(
            game_language(&exe, 480),
            Err(GameLanguageError::OtherFolder)
        );
        std::fs::write(&manifest, sample().to_text()).unwrap();
        assert_eq!(game_language(&exe, 480), Err(GameLanguageError::NoLanguage));
        let _ = std::fs::remove_dir_all(&library);
        assert_eq!(
            game_language(Path::new("game.exe"), 480),
            Err(GameLanguageError::NotInLibrary)
        );
    }

    #[test]
    fn other_paths_have_no_manifest() {
        for file in [
            Path::new("lib")
                .join("games")
                .join("Spacewar")
                .join("game.exe"),
            Path::new("lib")
                .join("common")
                .join("Spacewar")
                .join("game.exe"),
            Path::new("lib").join("steamapps").join("common"),
            Path::new("lib").join("steamapps").join("game.exe"),
        ] {
            assert_eq!(manifest_path_for_game_file(&file, 480), None, "{file:?}");
        }
    }
}
