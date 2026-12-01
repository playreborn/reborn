//! The objects the shim hands out: a pointer to a table of functions, as
//! the official client's objects are shaped (`docs/shim/objects.md`, step
//! 3a). Positions not listed here end the process with a log line.

use std::ffi::{CString, c_char, c_void};
use std::path::Path;
use std::sync::{Mutex, OnceLock};

use reborn_formats::app_manifest;

use crate::{log, not_implemented, session, text_arg};

/// Table positions per object; the highest recorded position is 40.
const SLOTS: usize = 48;

/// An object as games see it: its first field points to the table.
#[repr(C)]
struct Object {
    table: *const usize,
}

/// A built object, shareable between threads (it is never written after
/// it is built).
struct Built {
    object: Box<Object>,
    /// The same table, for the tests to read without raw pointers.
    #[cfg_attr(not(test), allow(dead_code))]
    table: &'static [usize; SLOTS],
}
// SAFETY: the object and its table are created once and only read
// afterwards; the pointer targets a leaked, never-freed table.
unsafe impl Send for Built {}
// SAFETY: as above.
unsafe impl Sync for Built {}

impl Built {
    fn new(table: [usize; SLOTS]) -> Self {
        let table: &'static [usize; SLOTS] = Box::leak(Box::new(table));
        Built {
            object: Box::new(Object {
                table: table.as_ptr(),
            }),
            table,
        }
    }

    fn pointer(&self) -> *mut c_void {
        (&*self.object as *const Object).cast_mut().cast()
    }
}

/// One stub per position that logs which position of which object was
/// called and stops.
macro_rules! stubs {
    ($object:literal) => {
        stubs!(@ $object; 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23
               24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47)
    };
    (@ $object:literal; $($n:literal)*) => {
        [$({
            extern "C" fn stub() -> usize {
                not_implemented(concat!($object, " position ", stringify!($n)))
            }
            stub as *const () as usize
        }),*]
    };
}

// ---- SteamClient (meanings.md, experiment 7) ----

/// Handle values Reborn gives out. The official client gave 1 for both in
/// every recorded run; their meaning is only that later calls pass them
/// back (experiment 7).
const PIPE: i32 = 1;
pub(crate) const USER: i32 = 1;

/// `CreateSteamPipe` confirmed in experiment 7.
extern "C" fn create_steam_pipe(_this: *const Object) -> i32 {
    PIPE
}

/// `ConnectToGlobalUser` confirmed in experiment 7.
extern "C" fn connect_to_global_user(_this: *const Object, _pipe: i32) -> i32 {
    USER
}

/// `GetISteamUtils` (pipe, version text), confirmed in experiment 7.
extern "C" fn get_utils_interface(
    _this: *const Object,
    _pipe: i32,
    version: *const c_char,
) -> *mut c_void {
    // SAFETY: games pass a NUL-terminated version text here
    // (`docs/shim/objects.md`).
    interface_or_stop(unsafe { text_arg(version) })
}

/// `GetISteamGenericInterface` and the per-interface `GetISteam…`
/// (user, pipe, version text), confirmed in experiment 7.
extern "C" fn get_user_interface(
    _this: *const Object,
    _user: i32,
    _pipe: i32,
    version: *const c_char,
) -> *mut c_void {
    // SAFETY: as above.
    interface_or_stop(unsafe { text_arg(version) })
}

/// `ReleaseUser`, confirmed (position 4 in 020, 021, 023; experiments 7, 11).
extern "C" fn release_user(_this: *const Object, _pipe: i32, _user: i32) {}

/// `BReleaseSteamPipe`, confirmed (position 1; experiments 7, 11).
extern "C" fn release_steam_pipe(_this: *const Object, _pipe: i32) -> bool {
    true
}

/// `BShutdownIfAllPipesClosed`, confirmed (23 in 020 and 021, 22 in 023;
/// experiments 7, 11).
extern "C" fn shutdown_if_all_pipes_closed(_this: *const Object) -> bool {
    true
}

/// `SetWarningMessageHook`, confirmed "(experiment 40, under A1 and A2)"
/// at `SteamClient020` 34, `SteamClient021` 32 and `SteamClient023` 30
/// (`meanings.md`, "`ISteamClient` warning hook" and experiment 40): the
/// first call passes one of the game's own functions in `rdx` (an
/// executable address outside `steamclient64`, W1 and W2), a later call
/// passes NULL. The meaning is from Valve's public `ISteamClient` page
/// (<https://partner.steamgames.com/doc/api/ISteamClient>), as read for
/// that experiment: a function pointer, void, "Passing NULL unhooks".
///
/// Reborn's choice, not a recording: the hook (or NULL) is accepted,
/// nothing is returned, nothing is stored and the hook is **never
/// called**. The page says warnings go to the hook when running under a
/// debugger and info messages only with `-debug_steamapi`; Reborn does
/// not emulate that, the shim has no warning messages of its own, and no
/// recording shows what a hook call would carry. The address is never
/// read or logged. No shadow-mode entry: there is no result to compare
/// (LOOP.md step 7). Since experiment 45 also at `SteamClient018` 34 and
/// `SteamClient019` 34, confirmed "(experiment 45, under A1 and A2)" with
/// the same recorded shape (one call per run, a function, never NULL so
/// far). A separate function from `SteamUtils009`'s, so each position
/// keeps its own provenance.
extern "C" fn client_set_warning_message_hook(_this: *const Object, _hook: *const c_void) {}

/// Position of `client_set_warning_message_hook` per version
/// (experiment 40 for 020, 021, 023; experiment 45 for 018 and 019).
const WARNING_HOOK_020: usize = 34;
const WARNING_HOOK_021: usize = 32;
const WARNING_HOOK_023: usize = 30;
const WARNING_HOOK_018_019: usize = 34;

fn interface_or_stop(version: Option<&str>) -> *mut c_void {
    match version.and_then(interface_for) {
        Some(object) => {
            log(&format!("handed out {}", version.unwrap_or("?")));
            object
        }
        None => not_implemented(&format!("interface {}", version.unwrap_or("?"))),
    }
}

/// Positions that took an interface version text with a user and a pipe
/// handle, per `SteamClient` version (`docs/shim/objects.md`, raw logs of
/// `coverage.md`).
const USER_INTERFACE_POSITIONS_020: &[usize] = &[
    5, 8, 10, 11, 12, 13, 15, 16, 17, 18, 19, 24, 27, 28, 29, 30, 31, 35, 36, 37, 38, 39, 40,
];
const USER_INTERFACE_POSITIONS_021: &[usize] = &[
    5, 8, 10, 11, 12, 13, 15, 16, 17, 18, 19, 24, 26, 27, 28, 29, 33, 34, 35, 36, 37, 38,
];
const USER_INTERFACE_POSITIONS_023: &[usize] = &[
    5, 8, 10, 11, 12, 13, 15, 16, 17, 18, 23, 25, 26, 27, 31, 32, 33, 34, 35, 36,
];

fn client_table(mut table: [usize; SLOTS], user_positions: &[usize]) -> [usize; SLOTS] {
    table[0] = create_steam_pipe as *const () as usize;
    table[2] = connect_to_global_user as *const () as usize;
    table[9] = get_utils_interface as *const () as usize;
    for &position in user_positions {
        table[position] = get_user_interface as *const () as usize;
    }
    table
}

/// The calls at close (experiments 7 and 11): position 4 `ReleaseUser`,
/// 1 `BReleaseSteamPipe`, and `BShutdownIfAllPipesClosed` at `shutdown`
/// (23 in 020 and 021, 22 in 023).
fn add_close_calls(table: &mut [usize; SLOTS], shutdown: usize) {
    table[1] = release_steam_pipe as *const () as usize;
    table[4] = release_user as *const () as usize;
    table[shutdown] = shutdown_if_all_pipes_closed as *const () as usize;
}

fn client_020() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = client_table(stubs!("SteamClient020"), USER_INTERFACE_POSITIONS_020);
        add_close_calls(&mut table, 23);
        table[WARNING_HOOK_020] = client_set_warning_message_hook as *const () as usize;
        Built::new(table)
    })
}

fn client_021() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = client_table(stubs!("SteamClient021"), USER_INTERFACE_POSITIONS_021);
        add_close_calls(&mut table, 23);
        table[WARNING_HOOK_021] = client_set_warning_message_hook as *const () as usize;
        Built::new(table)
    })
}

fn client_023() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = client_table(stubs!("SteamClient023"), USER_INTERFACE_POSITIONS_023);
        add_close_calls(&mut table, 22);
        table[WARNING_HOOK_023] = client_set_warning_message_hook as *const () as usize;
        Built::new(table)
    })
}

// ---- SteamClient018 and SteamClient019 (meanings.md, experiment 24) ----

/// The handle `CreateLocalUser` writes as the second pipe: 2 in every
/// recorded run (experiment 24, C and H).
const GAME_SERVER_PIPE: i32 = 2;

/// The user `CreateLocalUser` returned: 1 in every recorded run
/// (experiment 24, B).
const GAME_SERVER_USER: i32 = 1;

/// `k_EAccountTypeGameServer`, the only account type recorded at
/// position 3 (experiment 24, B; the `EAccountType` table of Valve's
/// `steam_api` page).
const ACCOUNT_TYPE_GAME_SERVER: i32 = 3;

/// The pipes open on the `SteamClient018`/`019` objects, for
/// `BShutdownIfAllPipesClosed` (experiment 24, F: false while the other
/// pipe is still open, true once both are released). A game uses one
/// `SteamClient` version, so one list for both is enough.
static OPEN_PIPES: Mutex<Vec<i32>> = Mutex::new(Vec::new());

fn open_pipes() -> std::sync::MutexGuard<'static, Vec<i32>> {
    OPEN_PIPES
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner())
}

/// Opens `pipe`; a second open of the same pipe was never recorded.
fn open_pipe(pipe: i32, what: &str) {
    let mut pipes = open_pipes();
    if pipes.contains(&pipe) {
        drop(pipes);
        not_implemented(&format!("{what} while pipe {pipe} is already open"));
    }
    pipes.push(pipe);
}

/// `CreateSteamPipe`, confirmed for 018 and 019 (experiment 24, A):
/// result 1, called once.
extern "C" fn create_steam_pipe_two(_this: *const Object) -> i32 {
    open_pipe(PIPE, "SteamClient018/019 position 0");
    PIPE
}

/// `CreateLocalUser` (pipe address, account type), confirmed for 018 and
/// 019 (experiment 24, B, C, H): writes the new pipe 2 at the address in
/// `rdx`, takes 3 = `k_EAccountTypeGameServer` and returns the user 1.
///
/// The shim has no `SteamGameServer…` object and no objects for the
/// second pipe (the official client handed other objects over it,
/// experiment 24, E), so every getter call on pipe 2 stops
/// (`get_on_first_pipe`). A null address or another account type was
/// never recorded and stops too.
extern "C" fn create_local_user(
    _this: *const Object,
    pipe_out: *mut i32,
    account_type: i32,
) -> i32 {
    if pipe_out.is_null() {
        not_implemented("SteamClient018/019 position 3 with a null pipe address");
    }
    if account_type != ACCOUNT_TYPE_GAME_SERVER {
        not_implemented(&format!(
            "SteamClient018/019 position 3 with account type {account_type}"
        ));
    }
    open_pipe(GAME_SERVER_PIPE, "SteamClient018/019 position 3");
    // SAFETY: `pipe_out` is not null; per Valve's `ISteamClient` page
    // `CreateLocalUser` takes an `HSteamPipe *` there, and the recorded
    // calls passed an address the game later read the pipe from
    // (experiment 24, H). An unaligned write needs no alignment.
    unsafe { pipe_out.write_unaligned(GAME_SERVER_PIPE) };
    GAME_SERVER_USER
}

/// `BReleaseSteamPipe` for 018 and 019 (experiment 24, F): lowest result
/// byte 1 for each open pipe. Releasing a pipe that is not open was never
/// recorded.
extern "C" fn release_steam_pipe_two(_this: *const Object, pipe: i32) -> bool {
    let mut pipes = open_pipes();
    let Some(index) = pipes.iter().position(|&open| open == pipe) else {
        drop(pipes);
        not_implemented(&format!(
            "SteamClient018/019 position 1 for pipe {pipe}, which is not open"
        ));
    };
    pipes.remove(index);
    true
}

/// `BShutdownIfAllPipesClosed` for 018 and 019 (experiment 24, F): false
/// while a pipe is still open, true once all are released.
extern "C" fn shutdown_if_all_pipes_closed_two(_this: *const Object) -> bool {
    open_pipes().is_empty()
}

/// Getters on 018 and 019 answer only on the first pipe; see
/// `create_local_user`.
fn get_on_first_pipe(pipe: i32, version: Option<&str>) -> *mut c_void {
    if pipe != PIPE {
        not_implemented(&format!(
            "SteamClient018/019 getter for {} on pipe {pipe} (no objects for the game server pipe)",
            version.unwrap_or("?")
        ));
    }
    interface_or_stop(version)
}

/// `GetISteamUtils` (pipe, version text) for 018 and 019 (experiment 24).
extern "C" fn get_utils_interface_two(
    _this: *const Object,
    pipe: i32,
    version: *const c_char,
) -> *mut c_void {
    // SAFETY: games pass a NUL-terminated version text here
    // (`docs/shim/objects.md`).
    get_on_first_pipe(pipe, unsafe { text_arg(version) })
}

/// `GetISteamGenericInterface` and the per-interface `GetISteam…` (user,
/// pipe, version text) for 018 and 019 (experiment 24).
extern "C" fn get_user_interface_two(
    _this: *const Object,
    _user: i32,
    pipe: i32,
    version: *const c_char,
) -> *mut c_void {
    // SAFETY: as above.
    get_on_first_pipe(pipe, unsafe { text_arg(version) })
}

/// `SetLocalIPBinding` at `SteamClient018` 7 and `SteamClient019` 7,
/// recorded as "`SetLocalIPBinding` (experiments 24 and 45, under A1, A2,
/// A3 and A4)" (`meanings.md`, "`SteamClient018` and `019` warning hook
/// and position 7"). Not a separating observation: with the hook
/// confirmed at 34, A3 (each page function at most one position per
/// version) takes `SetWarningMessageHook(null)` off 7, and A4 (a `uint32`
/// result clears the upper half of `rax`) with the recorded wide `rax`
/// rules out `GetIPCCallCount`. Recorded shape (experiments 24 and 45):
/// one call per run, right before 3 (`CreateLocalUser`), `rdx` 0 and a
/// small `r8` (at most 0xffff). Valve's public `ISteamClient` page
/// (<https://partner.steamgames.com/doc/api/ISteamClient>, read again
/// 2026-12-01): `void SetLocalIPBinding( uint32 unIP, uint16 usPort )`,
/// "Set the local IP and Port to bind to.", so no result; the wide `rax`
/// recorded is a leftover.
///
/// Reborn's choice, not a recording: the IP and port are accepted and
/// ignored, nothing is returned or stored. Reborn does not bind sockets
/// for the game and the shim has no game server connection to bind; no
/// recording shows what the official client does with the values. The
/// page's "must be set before calling CreateLocalUser" is a rule for the
/// caller and is not checked. No shadow-mode entry: there is no result to
/// compare (LOOP.md step 7).
extern "C" fn set_local_ip_binding(_this: *const Object, _ip: u32, _port: u16) {}

/// Position of `set_local_ip_binding` in 018 and 019 (experiment 45).
const LOCAL_IP_BINDING_018_019: usize = 7;

/// The confirmed positions of 018 and 019: from experiment 24 0, 2, 3, 9,
/// 12, the per-interface getters 5, 6 and 26 (26 recorded only in 019,
/// confirmed for both by the plan), and the calls at close 4, 1, 23; from
/// experiment 45 7 (`SetLocalIPBinding`) and 34 (`SetWarningMessageHook`).
/// Position 38 stays a stop (objects, no page function).
fn client_two_pipes(mut table: [usize; SLOTS]) -> [usize; SLOTS] {
    table[0] = create_steam_pipe_two as *const () as usize;
    table[1] = release_steam_pipe_two as *const () as usize;
    table[2] = connect_to_global_user as *const () as usize;
    table[3] = create_local_user as *const () as usize;
    table[4] = release_user as *const () as usize;
    table[LOCAL_IP_BINDING_018_019] = set_local_ip_binding as *const () as usize;
    table[WARNING_HOOK_018_019] = client_set_warning_message_hook as *const () as usize;
    table[9] = get_utils_interface_two as *const () as usize;
    for position in [5, 6, 12, 26] {
        table[position] = get_user_interface_two as *const () as usize;
    }
    table[23] = shutdown_if_all_pipes_closed_two as *const () as usize;
    table
}

fn client_018() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| Built::new(client_two_pipes(stubs!("SteamClient018"))))
}

fn client_019() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| Built::new(client_two_pipes(stubs!("SteamClient019"))))
}

// ---- SteamUtils009 and SteamUtils010 (meanings.md, confirmed) ----

/// `GetAppID`, confirmed (experiments 3 to 5 for 010, 15 for 009): the
/// app `rebornd` started this process for.
extern "C" fn get_app_id(_this: *const Object) -> u32 {
    match session::get() {
        Some(session) => session.app_id,
        None => not_implemented("SteamUtils position 9 without a session"),
    }
}

/// `GetCurrentBatteryPower`, confirmed (experiment 10 for 010, 15 for
/// 009): 255 on AC power,
/// otherwise the battery level in percent (`crate::power`).
extern "C" fn get_current_battery_power(_this: *const Object) -> u8 {
    crate::power::battery_power()
}

/// Positions 9 and 14, the same in 009 and 010 (experiments 3, 10, 15).
fn add_utils(table: &mut [usize; SLOTS]) {
    table[9] = get_app_id as *const () as usize;
    table[14] = get_current_battery_power as *const () as usize;
}

/// `SetWarningMessageHook`, `SteamUtils009` position 16, confirmed
/// "(experiment 31, under A1 and A2)" (`meanings.md`, "`SteamUtils009` 16:
/// candidate `SetWarningMessageHook`" and experiment 31): the game passes
/// one of its own functions in `rdx` (an executable address outside
/// `steamclient64`, U1 and U2) and reads no result (`rax` was leftover at
/// every call, U3). The meaning is from Valve's public `ISteamUtils` page
/// (<https://partner.steamgames.com/doc/api/ISteamUtils>), as read for
/// that experiment: a function pointer, void (the table in `meanings.md`).
///
/// Reborn's choice, not a recording: the hook is accepted and **never
/// called**, and nothing is stored. The shim has no warning messages of
/// its own to pass on, and calling into a game function whose arguments
/// no recording shows would be a guess. A later hook replacing an earlier
/// one (Dark Deception sets it twice on one object) needs nothing either.
/// The address is never read or logged. No shadow-mode entry: there is no
/// result to compare (LOOP.md step 7 asks for one only where Reborn
/// computes an answer). Only 009: `SteamUtils010` position 16 was never
/// recorded, so it stays a stop.
extern "C" fn set_warning_message_hook(_this: *const Object, _hook: *const c_void) {}

fn utils_009() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamUtils009");
        add_utils(&mut table);
        table[16] = set_warning_message_hook as *const () as usize;
        Built::new(table)
    })
}

fn utils_010() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamUtils010");
        add_utils(&mut table);
        Built::new(table)
    })
}

// ---- SteamController007/008 and SteamInput006 (meanings.md, experiments 13 and 16) ----

/// `RunFrame`, `SteamController007` and `SteamController008` position 2,
/// confirmed in experiment 16 (`meanings.md`, "`SteamController007`/`008`
/// position 2 and `SteamInput001` position 2 / `SteamInput006` position 3:
/// `RunFrame`", with the residual judgement written there). Valve's public
/// `ISteamController` page, as quoted there, gives it no argument and no
/// result; the recorded calls had 0 in `rdx` and a leftover in `rax`
/// (prediction A), so nothing is read and nothing is returned.
///
/// Reborn's choice, not a recording: the shim has no controller input
/// yet, so the call changes nothing. No shadow-mode entry: there is no
/// result to compare (LOOP.md step 7).
extern "C" fn controller_run_frame(_this: *const Object) {}

/// `RunFrame(bReservedValue)`, `SteamInput006` position 3, confirmed in
/// experiment 16 (as [`controller_run_frame`]). The page as quoted in
/// `meanings.md` gives it one true/false argument and no result; `rdx` was
/// 0, or 1 in the calls Baldi's Basics and HoloCure made after `Init`. The
/// argument is taken as a byte and never read (a `bool` parameter would
/// claim more about the register than the recordings show). Nothing is
/// returned and nothing changes, as for [`controller_run_frame`].
extern "C" fn input_run_frame(_this: *const Object, _reserved: u8) {}

/// `Init`, `SteamInput006` position 0, confirmed
/// in experiment 13 (`meanings.md`, "More candidates from the gap list
/// (loop iteration 3)" and the result of experiment 13, part B): called
/// once, before any other `SteamInput006` call, with 0 or 1 in `rdx`, and
/// it returned true in Baldi's Basics, Chronigma and HoloCure. The page, as
/// read for that experiment, names one true/false argument ("call
/// RunFrame yourself") and a true/false result.
///
/// The answer is true, the recorded result, with no condition: Reborn
/// sets nothing up for it (the shim reads no controllers yet), so there is
/// nothing that could fail. The argument is taken as a byte and not read:
/// `RunFrame` changes nothing either way. Shadowed in the proxy
/// (`crates/shim-observe`, `Shadow::InputInit`).
extern "C" fn input_init(_this: *const Object, _call_run_frame_yourself: u8) -> bool {
    true
}

fn controller_007() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamController007");
        table[2] = controller_run_frame as *const () as usize;
        Built::new(table)
    })
}

fn controller_008() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamController008");
        table[2] = controller_run_frame as *const () as usize;
        Built::new(table)
    })
}

/// Positions 0 and 3 only; position 6 (candidate
/// `GetConnectedControllers`) and every other position stop.
fn input_006() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamInput006");
        table[0] = input_init as *const () as usize;
        table[3] = input_run_frame as *const () as usize;
        Built::new(table)
    })
}

// ---- STEAMAPPS_INTERFACE_VERSION008 (meanings.md, experiment 8) ----

/// What the shim answers for `BIsSubscribed`, given `rebornd`'s response
/// to `AppOwnership` for the session's app: the lowest byte of the result,
/// 1 or 0 (experiment 8 recorded 1 for owned games), or `None` when there
/// is no real answer. `Unavailable` (any reason), any other response and a
/// failed request are never turned into an answer (ADR 0055, "Honest
/// failure"): no recorded behaviour says what the official client does
/// then, so the caller stops the game.
pub(crate) fn subscribed_answer(
    response: &Result<reborn_shim_protocol::Response, session::RequestError>,
) -> Option<u8> {
    match response {
        Ok(reborn_shim_protocol::Response::Ownership { owned }) => Some(u8::from(*owned)),
        _ => None,
    }
}

/// `BIsSubscribed`, position 0, confirmed (experiment 8, maintainer OK
/// 2026-11-22). Answer mode in the shim is allowed by the maintainer for
/// this call, for the game itself only, after shadow mode matched in three
/// games (`meanings.md`, "Shadow mode with real account data:
/// `BIsSubscribed`"). The answer is `rebornd`'s `AppOwnership` for the
/// session's own app, from the account's licence list (ADR 0055). `rdx`
/// and `r8` held a 1 and a value that is not an address in the recording;
/// the function takes no arguments, so they are not read. The result is a
/// `u8`: the game reads the lowest byte (experiment 8, prediction 2).
/// Whether the app is owned is account data: it is not logged.
extern "C" fn is_subscribed(_this: *const Object) -> u8 {
    let Some(app_id) = session::get().map(|session| session.app_id) else {
        not_implemented("STEAMAPPS_INTERFACE_VERSION008 position 0 without a session");
    };
    let response = session::request(reborn_shim_protocol::Request::AppOwnership { app_id });
    match subscribed_answer(&response) {
        Some(answer) => answer,
        None => {
            let why = match &response {
                Ok(reborn_shim_protocol::Response::Unavailable { reason }) => {
                    format!("rebornd has no answer ({reason:?})")
                }
                Ok(_) => "rebornd answered something else".to_owned(),
                Err(error) => error.to_string(),
            };
            not_implemented(&format!(
                "STEAMAPPS_INTERFACE_VERSION008 position 0 (BIsSubscribed): {why}"
            ))
        }
    }
}

/// Reborn's answer to `GetCurrentGameLanguage` for the game whose
/// executable is `game_file` and whose app is `app_id`: the app manifest's
/// `UserConfig` -> `language`, the language the official client starts the
/// game in (`meanings.md`, experiment 41, assumption A3).
///
/// The manifest is the one of the library the executable lies in
/// (`<library>/steamapps/appmanifest_<app_id>.acf`); its `appid` and its
/// `installdir` must be the game's (`reborn_formats::app_manifest::
/// game_language`). The result must be what experiment 41 recorded (L2):
/// one name of lower-case letters `a`-`z` only. Anything else (no such
/// library, no or another manifest, no language, a different shape) is an
/// error with the reason: no recorded behaviour says what the official
/// client answers then, so no language is made up. Manifests Reborn writes
/// have an empty `UserConfig`, so a game Reborn installed has no answer
/// until Reborn keeps a language setting itself.
///
/// The observation proxy's shadow entry (`crates/shim-observe`,
/// `Shadow::GameLanguage`) takes the same steps; change both together.
pub(crate) fn game_language(game_file: &Path, app_id: u32) -> Result<String, String> {
    let language = app_manifest::game_language(game_file, app_id).map_err(|e| e.to_string())?;
    if language.is_empty() || !language.bytes().all(|byte| byte.is_ascii_lowercase()) {
        return Err("the manifest language is not one lower-case word".to_owned());
    }
    Ok(language)
}

/// `GetCurrentGameLanguage`, position 4, confirmed (experiment 41, under
/// A1 and A3): a pointer to a NUL-terminated language name. The recorded
/// result pointed into the official client's image and was the same in
/// every call (a static text, `meanings.md`); Reborn's text is computed
/// once per process ([`game_language`]) and kept for the process lifetime,
/// so the pointer stays valid and the same. The function takes no
/// arguments; the leftovers in `rdx`, `r8` and `r9` are not read. Without
/// an answer the process stops with the reason.
extern "C" fn current_game_language(_this: *const Object) -> *const c_char {
    static LANGUAGE: OnceLock<Result<CString, String>> = OnceLock::new();
    let Some(app_id) = session::get().map(|session| session.app_id) else {
        not_implemented("STEAMAPPS_INTERFACE_VERSION008 position 4 without a session");
    };
    let language = LANGUAGE.get_or_init(|| {
        let game_file = std::env::current_exe()
            .map_err(|error| format!("the game's path is not known ({})", error.kind()))?;
        let language = game_language(&game_file, app_id)?;
        // `game_language` lets only `a`-`z` through, so there is no NUL.
        CString::new(language).map_err(|_| "the language holds a NUL".to_owned())
    });
    match language {
        Ok(language) => language.as_ptr(),
        Err(why) => not_implemented(&format!(
            "STEAMAPPS_INTERFACE_VERSION008 position 4 (GetCurrentGameLanguage): {why}"
        )),
    }
}

/// Positions 0 (`BIsSubscribed`) and 4 (`GetCurrentGameLanguage`) are
/// answered. Positions 7 (`BIsDlcInstalled` or `BIsSubscribedApp`) and 6
/// are not confirmed as one meaning (ADR 0055 stage 2), and stay stubs
/// that stop the game.
fn apps_008() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("STEAMAPPS_INTERFACE_VERSION008");
        table[0] = is_subscribed as *const () as usize;
        table[4] = current_game_language as *const () as usize;
        Built::new(table)
    })
}

// ---- SteamUser020, 021 and 023 (meanings.md, experiments 38 and 48) ----

/// The Steam ID `GetSteamID` writes, given the daemon's protocol version
/// and a way to ask it: `Ok` only with `rebornd`'s `SteamId` answer (ADR
/// 0068). A daemon older than 0.6 is not asked (it would close the
/// connection on the unknown line); `Unavailable` (signed out, another
/// account, not this session's business), any other response and a failed
/// request are never turned into an ID (ADR 0055, "Honest failure"): the
/// `Err` says why, for the stop line. Neither side ever holds the ID in
/// the `Err`.
pub(crate) fn steam_id_for(
    version: reborn_shim_protocol::Version,
    ask: impl FnOnce() -> Result<reborn_shim_protocol::Response, session::RequestError>,
) -> Result<u64, String> {
    use reborn_shim_protocol::Response;
    if !version.has_steam_id() {
        return Err(format!(
            "rebornd speaks protocol {}.{}, the Steam ID needs 0.6",
            version.major, version.minor
        ));
    }
    match ask() {
        Ok(Response::SteamId { steam_id }) => Ok(steam_id.get()),
        Ok(Response::Unavailable { reason }) => Err(format!("rebornd has no answer ({reason:?})")),
        Ok(_) => Err("rebornd answered something else".to_owned()),
        Err(error) => Err(error.to_string()),
    }
}

/// `GetSteamID`, `SteamUser020`, `SteamUser021` and `SteamUser023`
/// position 2. `020` and `023` are confirmed as "`GetSteamID` (experiment
/// 38, under A1)" (`meanings.md`, experiment 38 (repeat, 2026-12-01):
/// matched in Dark Deception and Gravitas on `020` and A Park Full of Cats
/// on `023`); `021` as "`GetSteamID` (experiment 48, under A1)"
/// (`meanings.md`, experiment 48, 2026-12-01: experiment 38's predictions,
/// matched in Baldi's Basics Classic Remastered and HoloCure - Save the
/// Fans!). The meaning is from Valve's public `ISteamUser` page
/// (<https://partner.steamgames.com/doc/api/ISteamUser>, as read for those
/// experiments): "the Steam ID of the account currently logged into the
/// Steam client", returned as a class.
///
/// The recorded shape (all 554 recorded calls, `meanings.md`, "The
/// account's Steam ID: `SteamUser` position 2 and callback 0x44d", and the
/// 19 recorded calls on `021` and `022` of experiment 48's plan): `rcx` is
/// the object, `rdx` an 8-byte aligned address on the game's stack, and
/// the result is that same address. Experiments 38 and 48 found the
/// account's Steam ID in the 8 bytes there right after the call, as a
/// little-endian 64-bit number (their assumption A2). So the shim writes
/// the 8 bytes of the ID to the address in `rdx` and returns that address;
/// `r8` and `r9` were never used and are not taken.
///
/// The ID is `rebornd`'s `SteamId` answer (ADR 0068): the Steam ID of the
/// Valve session the game was launched in, asked per call, never cached
/// and never logged. No answer stops the game; so do a null address and a
/// daemon older than protocol 0.6. `SteamUser022` position 2 is the same
/// candidate but was not run (experiment 48, "not run"): no object.
extern "C" fn get_steam_id(_this: *const Object, out: *mut u64) -> *mut u64 {
    if out.is_null() {
        not_implemented("SteamUser020/021/023 position 2 (GetSteamID) with a null result address");
    }
    let Some(version) = session::get().map(|session| session.version) else {
        not_implemented("SteamUser020/021/023 position 2 (GetSteamID) without a session");
    };
    let steam_id = match steam_id_for(version, || {
        session::request(reborn_shim_protocol::Request::SteamId)
    }) {
        Ok(steam_id) => steam_id,
        Err(why) => not_implemented(&format!(
            "SteamUser020/021/023 position 2 (GetSteamID): {why}"
        )),
    };
    // SAFETY: `out` is not null; in every recorded call it was the address
    // of 8 writable bytes on the caller's stack that the caller read the
    // Steam ID from after the return (experiments 38 and 48). An unaligned write
    // needs no alignment.
    unsafe { out.write_unaligned(steam_id) };
    out
}

fn user_020() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamUser020");
        table[2] = get_steam_id as *const () as usize;
        Built::new(table)
    })
}

/// `SteamUser021`: only position 2 (experiment 48); every other position
/// stops the game.
fn user_021() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamUser021");
        table[2] = get_steam_id as *const () as usize;
        Built::new(table)
    })
}

fn user_023() -> &'static Built {
    static OBJECT: OnceLock<Built> = OnceLock::new();
    OBJECT.get_or_init(|| {
        let mut table = stubs!("SteamUser023");
        table[2] = get_steam_id as *const () as usize;
        Built::new(table)
    })
}

/// The version texts the shim has an object for.
pub fn known_interfaces() -> &'static [&'static str] {
    &[
        "SteamClient018",
        "SteamClient019",
        "SteamClient020",
        "SteamClient021",
        "SteamClient023",
        "SteamUtils009",
        "SteamUtils010",
        "STEAMAPPS_INTERFACE_VERSION008",
        "SteamController007",
        "SteamController008",
        "SteamInput006",
        "SteamUser020",
        "SteamUser021",
        "SteamUser023",
    ]
}

/// The shim's object for a version text, if it has one.
pub fn interface_for(version: &str) -> Option<*mut c_void> {
    built_for(version).map(Built::pointer)
}

fn built_for(version: &str) -> Option<&'static Built> {
    let built = match version {
        "SteamClient018" => client_018(),
        "SteamClient019" => client_019(),
        "SteamClient020" => client_020(),
        "SteamClient021" => client_021(),
        "SteamClient023" => client_023(),
        "SteamUtils009" => utils_009(),
        "SteamUtils010" => utils_010(),
        "STEAMAPPS_INTERFACE_VERSION008" => apps_008(),
        "SteamController007" => controller_007(),
        "SteamController008" => controller_008(),
        "SteamInput006" => input_006(),
        "SteamUser020" => user_020(),
        "SteamUser021" => user_021(),
        "SteamUser023" => user_023(),
        _ => return None,
    };
    Some(built)
}

#[cfg(test)]
mod tests {
    use super::*;
    use reborn_shim_protocol::{PROTOCOL_VERSION, Session};

    /// The function at `position` of the table of the object for
    /// `version`, read without going through raw pointers.
    fn slot_of(version: &str, position: usize) -> usize {
        built_for(version).map_or(0, |built| built.table[position])
    }

    fn object(version: &str) -> *mut c_void {
        interface_for(version).unwrap_or(std::ptr::null_mut())
    }

    #[test]
    fn only_known_texts_get_objects() {
        for version in known_interfaces() {
            assert!(interface_for(version).is_some(), "{version}");
        }
        assert!(interface_for("SteamClient017").is_none());
        assert!(interface_for("SteamUtils008").is_none());
        assert!(
            interface_for("SteamUser022").is_none(),
            "SteamUser022 position 2 was not run (experiment 48)"
        );
        assert!(
            interface_for("STEAMAPPS_INTERFACE_VERSION009").is_none(),
            "009 (asked by the SteamClient023 game) has no confirmed meaning"
        );
        assert_eq!(
            object("SteamClient020"),
            object("SteamClient020"),
            "one object per text"
        );
    }

    #[test]
    fn steam_client_answers_pipe_user_and_utils() {
        for version in ["SteamClient020", "SteamClient021", "SteamClient023"] {
            let client = object(version);
            // SAFETY: positions 0, 2 and 9 hold the functions with these
            // signatures (`client_table`).
            unsafe {
                let pipe: extern "C" fn(*const Object) -> i32 =
                    std::mem::transmute(slot_of(version, 0));
                let user: extern "C" fn(*const Object, i32) -> i32 =
                    std::mem::transmute(slot_of(version, 2));
                let utils: extern "C" fn(*const Object, i32, *const c_char) -> *mut c_void =
                    std::mem::transmute(slot_of(version, 9));
                let generic: extern "C" fn(*const Object, i32, i32, *const c_char) -> *mut c_void =
                    std::mem::transmute(slot_of(version, 12));
                let p = pipe(client.cast());
                let u = user(client.cast(), p);
                assert_eq!((p, u), (1, 1), "{version}");
                let text = c"SteamUtils010";
                assert_eq!(
                    utils(client.cast(), p, text.as_ptr()),
                    object("SteamUtils010")
                );
                assert_eq!(
                    generic(client.cast(), u, p, text.as_ptr()),
                    object("SteamUtils010")
                );
            }
        }
    }

    #[test]
    fn per_interface_positions_differ_by_version() {
        let generic = get_user_interface as *const () as usize;
        assert_eq!(
            slot_of("SteamClient020", 30),
            generic,
            "MUSICREMOTE at 30 in 020"
        );
        assert_ne!(
            slot_of("SteamClient023", 30),
            generic,
            "30 is not an interface in 023"
        );
        assert_eq!(slot_of("SteamClient023", 23), generic, "HTTP at 23 in 023");
        assert_ne!(
            slot_of("SteamClient020", 23),
            generic,
            "23 is the shutdown in 020"
        );
        assert_eq!(
            slot_of("SteamClient020", 23),
            shutdown_if_all_pipes_closed as *const () as usize
        );
        let shutdown = shutdown_if_all_pipes_closed as *const () as usize;
        assert_eq!(
            slot_of("SteamClient021", 23),
            shutdown,
            "021 shuts down at 23"
        );
        assert_eq!(
            slot_of("SteamClient023", 22),
            shutdown,
            "023 shuts down at 22"
        );
        for version in ["SteamClient020", "SteamClient021", "SteamClient023"] {
            assert_eq!(
                slot_of(version, 4),
                release_user as *const () as usize,
                "{version}"
            );
            assert_eq!(
                slot_of(version, 1),
                release_steam_pipe as *const () as usize,
                "{version}"
            );
        }
    }

    #[test]
    fn steam_clients_accept_the_warning_hook_and_never_call_it() {
        static CALLED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
        // Any executable function of the "game"; the hook's arguments
        // were never recorded, so this claims no shape.
        extern "C" fn hook() {
            CALLED.store(true, std::sync::atomic::Ordering::SeqCst);
        }
        for (version, position) in [
            ("SteamClient020", 34),
            ("SteamClient021", 32),
            ("SteamClient023", 30),
            ("SteamClient018", 34),
            ("SteamClient019", 34),
        ] {
            assert_eq!(
                slot_of(version, position),
                client_set_warning_message_hook as *const () as usize,
                "{version} {position}"
            );
            // SAFETY: the position holds `client_set_warning_message_hook`,
            // with this signature.
            let set: extern "C" fn(*const Object, *const c_void) =
                unsafe { std::mem::transmute(slot_of(version, position)) };
            let client = object(version).cast::<Object>().cast_const();
            // A function first, then NULL, as recorded (experiment 40;
            // 018 and 019 made only the first call in experiment 45, NULL
            // is accepted there as the page's "Passing NULL will unhook").
            set(client, hook as *const () as *const c_void);
            set(client, std::ptr::null());
        }
        assert!(!CALLED.load(std::sync::atomic::Ordering::SeqCst));
    }

    #[test]
    fn client_warning_hook_is_only_at_the_confirmed_positions() {
        let hook = client_set_warning_message_hook as *const () as usize;
        for (version, confirmed) in [
            ("SteamClient020", Some(34)),
            ("SteamClient021", Some(32)),
            ("SteamClient023", Some(30)),
            ("SteamClient018", Some(34)),
            ("SteamClient019", Some(34)),
            ("SteamUtils009", None),
            ("SteamUtils010", None),
        ] {
            for position in (0..SLOTS).filter(|&p| Some(p) != confirmed) {
                assert_ne!(slot_of(version, position), hook, "{version} {position}");
            }
        }
        for version in [
            "SteamClient018",
            "SteamClient019",
            "SteamClient020",
            "SteamClient021",
            "SteamClient023",
        ] {
            for position in 0..SLOTS {
                assert_ne!(
                    slot_of(version, position),
                    set_warning_message_hook as *const () as usize,
                    "{version} {position}: the SteamUtils009 function"
                );
            }
        }
    }

    #[test]
    fn two_pipe_clients_have_only_the_confirmed_positions() {
        let implemented = [
            (0, create_steam_pipe_two as *const () as usize),
            (1, release_steam_pipe_two as *const () as usize),
            (2, connect_to_global_user as *const () as usize),
            (3, create_local_user as *const () as usize),
            (4, release_user as *const () as usize),
            (5, get_user_interface_two as *const () as usize),
            (6, get_user_interface_two as *const () as usize),
            (7, set_local_ip_binding as *const () as usize),
            (9, get_utils_interface_two as *const () as usize),
            (12, get_user_interface_two as *const () as usize),
            (23, shutdown_if_all_pipes_closed_two as *const () as usize),
            (26, get_user_interface_two as *const () as usize),
            (34, client_set_warning_message_hook as *const () as usize),
        ];
        for version in ["SteamClient018", "SteamClient019"] {
            for (position, function) in implemented {
                assert_eq!(slot_of(version, position), function, "{version} {position}");
            }
            for position in (0..SLOTS).filter(|p| !implemented.iter().any(|(i, _)| i == p)) {
                assert!(
                    !implemented
                        .iter()
                        .any(|&(_, function)| function == slot_of(version, position)),
                    "{version} {position} must stay a stop"
                );
            }
        }
        assert_ne!(object("SteamClient018"), object("SteamClient019"));
    }

    /// `SetLocalIPBinding` is only at 7 of 018 and 019 (experiment 45);
    /// no other `SteamClient` version has it.
    #[test]
    fn local_ip_binding_is_only_at_018_and_019_position_7() {
        let binding = set_local_ip_binding as *const () as usize;
        for (version, confirmed) in [
            ("SteamClient018", Some(7)),
            ("SteamClient019", Some(7)),
            ("SteamClient020", None),
            ("SteamClient021", None),
            ("SteamClient023", None),
        ] {
            for position in 0..SLOTS {
                assert_eq!(
                    slot_of(version, position) == binding,
                    Some(position) == confirmed,
                    "{version} {position}"
                );
            }
        }
    }

    /// The whole recorded sequence of experiment 24 on both versions:
    /// Gravitas (018) releases pipe 2 first, Dark Deception (019) pipe 1
    /// first. The only test that uses the pipe list.
    #[test]
    fn two_pipe_clients_open_and_close_as_recorded() {
        for (version, first, second) in [("SteamClient018", 2, 1), ("SteamClient019", 1, 2)] {
            let client = object(version).cast::<Object>().cast_const();
            // SAFETY: the positions hold the functions with these
            // signatures (`client_two_pipes`); `q` is a writable `i32`.
            unsafe {
                let pipe: extern "C" fn(*const Object) -> i32 =
                    std::mem::transmute(slot_of(version, 0));
                let user: extern "C" fn(*const Object, i32) -> i32 =
                    std::mem::transmute(slot_of(version, 2));
                let local_user: extern "C" fn(*const Object, *mut i32, i32) -> i32 =
                    std::mem::transmute(slot_of(version, 3));
                let warning_hook: extern "C" fn(*const Object, *const c_void) =
                    std::mem::transmute(slot_of(version, 34));
                let ip_binding: extern "C" fn(*const Object, u32, u16) =
                    std::mem::transmute(slot_of(version, 7));
                let utils: extern "C" fn(*const Object, i32, *const c_char) -> *mut c_void =
                    std::mem::transmute(slot_of(version, 9));
                let generic: extern "C" fn(*const Object, i32, i32, *const c_char) -> *mut c_void =
                    std::mem::transmute(slot_of(version, 12));
                let release_user: extern "C" fn(*const Object, i32, i32) =
                    std::mem::transmute(slot_of(version, 4));
                let release_pipe: extern "C" fn(*const Object, i32) -> bool =
                    std::mem::transmute(slot_of(version, 1));
                let shutdown: extern "C" fn(*const Object) -> bool =
                    std::mem::transmute(slot_of(version, 23));

                let p = pipe(client);
                let u = user(client, p);
                assert_eq!((p, u), (1, 1), "{version}");
                let text = c"SteamUtils009";
                assert_eq!(utils(client, p, text.as_ptr()), object("SteamUtils009"));
                // 34 right after 9, with one of the game's functions
                // (experiments 24 and 45); the hook is never called.
                extern "C" fn hook() {}
                warning_hook(client, hook as *const () as *const c_void);
                assert_eq!(
                    generic(client, 0, p, text.as_ptr()),
                    object("SteamUtils009"),
                    "user 0, as recorded"
                );

                // 7 right before 3, `rdx` 0 and the recorded small `r8`
                // (experiments 24 and 45); accepted and ignored.
                ip_binding(client, 0, 0x1e62);
                let mut q = 0i32;
                let v = local_user(client, &mut q, 3);
                assert_eq!((q, v), (2, 1), "{version}");

                for (pipe, last) in [(first, false), (second, true)] {
                    release_user(client, pipe, 1);
                    assert!(release_pipe(client, pipe), "{version} pipe {pipe}");
                    assert_eq!(shutdown(client), last, "{version} after pipe {pipe}");
                }
            }
        }
    }

    #[cfg(windows)]
    #[test]
    fn battery_power_is_a_percentage_or_255() {
        for version in ["SteamUtils009", "SteamUtils010"] {
            // SAFETY: position 14 holds `get_current_battery_power`.
            let power: extern "C" fn(*const Object) -> u8 =
                unsafe { std::mem::transmute(slot_of(version, 14)) };
            let value = power(object(version).cast());
            assert!(value == 255 || value <= 100, "{version}: {value}");
        }
    }

    #[test]
    fn utils_009_accepts_the_warning_hook_and_never_calls_it() {
        static CALLED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
        // Any executable function of the "game"; the hook's arguments
        // were never recorded, so this claims no shape.
        extern "C" fn hook() {
            CALLED.store(true, std::sync::atomic::Ordering::SeqCst);
        }
        assert_eq!(
            slot_of("SteamUtils009", 16),
            set_warning_message_hook as *const () as usize
        );
        // SAFETY: position 16 of 009 holds `set_warning_message_hook`,
        // with this signature.
        let set: extern "C" fn(*const Object, *const c_void) =
            unsafe { std::mem::transmute(slot_of("SteamUtils009", 16)) };
        let utils = object("SteamUtils009").cast::<Object>().cast_const();
        // Twice, as Dark Deception does, then a null hook.
        set(utils, hook as *const () as *const c_void);
        set(utils, hook as *const () as *const c_void);
        set(utils, std::ptr::null());
        assert!(!CALLED.load(std::sync::atomic::Ordering::SeqCst));
    }

    #[test]
    fn warning_hook_is_only_at_009_position_16() {
        let hook = set_warning_message_hook as *const () as usize;
        for position in 0..SLOTS {
            assert_ne!(slot_of("SteamUtils010", position), hook, "010 {position}");
        }
        for position in (0..SLOTS).filter(|&p| p != 16) {
            assert_ne!(slot_of("SteamUtils009", position), hook, "009 {position}");
        }
    }

    #[test]
    fn input_objects_answer_only_the_confirmed_positions() {
        let run_frame = controller_run_frame as *const () as usize;
        for version in ["SteamController007", "SteamController008"] {
            assert_eq!(slot_of(version, 2), run_frame, "{version}");
            for position in (0..SLOTS).filter(|&p| p != 2) {
                let slot = slot_of(version, position);
                assert_ne!(slot, run_frame, "{version} {position} must stay a stop");
                assert_ne!(slot, 0, "{version} {position}");
            }
        }
        let init = input_init as *const () as usize;
        let input_frame = input_run_frame as *const () as usize;
        assert_eq!(slot_of("SteamInput006", 0), init);
        assert_eq!(slot_of("SteamInput006", 3), input_frame);
        for position in (0..SLOTS).filter(|&p| p != 0 && p != 3) {
            let slot = slot_of("SteamInput006", position);
            assert!(
                slot != init && slot != input_frame && slot != 0,
                "SteamInput006 {position} must stay a stop"
            );
        }
        assert!(
            interface_for("SteamInput001").is_none(),
            "SteamInput001 position 2 is only narrowed"
        );
        assert_ne!(object("SteamController007"), object("SteamController008"));
    }

    /// The recorded order of experiments 13 and 16: `Init` once with 0 or
    /// 1 (Baldi's Basics, Chronigma, HoloCure), then per frame the
    /// `SteamInput006` `RunFrame` followed by the `SteamController008` one.
    #[test]
    fn input_init_is_true_and_run_frames_return() {
        let input = object("SteamInput006").cast::<Object>().cast_const();
        let controller = object("SteamController008").cast::<Object>().cast_const();
        // SAFETY: positions 0 and 3 of `SteamInput006` and 2 of
        // `SteamController008` hold the functions with these signatures
        // (`input_006`, `controller_008`).
        unsafe {
            let init: extern "C" fn(*const Object, u8) -> bool =
                std::mem::transmute(slot_of("SteamInput006", 0));
            let input_frame: extern "C" fn(*const Object, u8) =
                std::mem::transmute(slot_of("SteamInput006", 3));
            let controller_frame: extern "C" fn(*const Object) =
                std::mem::transmute(slot_of("SteamController008", 2));
            for argument in [0, 1] {
                assert!(init(input, argument), "Init({argument})");
                for _ in 0..3 {
                    input_frame(input, argument);
                    controller_frame(controller);
                }
            }
        }
    }

    /// The getters hand the new objects out by text, at the positions
    /// `objects.md` recorded (stage 3): `SteamInput006` at 12 and 36 of
    /// 021 and at 12 and 34 of 023, `SteamController008` at 12 of both, and
    /// `SteamController007` at 26 of 018 and 019 (experiment 24).
    #[test]
    fn getters_hand_out_the_input_objects() {
        fn getter(version: &str, position: usize) -> impl Fn(&std::ffi::CStr) -> *mut c_void {
            // SAFETY: the position holds a per-interface getter with this
            // signature (`client_table`, `client_two_pipes`).
            let get: extern "C" fn(*const Object, i32, i32, *const c_char) -> *mut c_void =
                unsafe { std::mem::transmute(slot_of(version, position)) };
            let client = object(version);
            move |text| get(client.cast(), 1, 1, text.as_ptr())
        }
        for (version, position) in [
            ("SteamClient021", 12),
            ("SteamClient021", 36),
            ("SteamClient023", 12),
            ("SteamClient023", 34),
        ] {
            assert_eq!(
                getter(version, position)(c"SteamInput006"),
                object("SteamInput006"),
                "{version} {position}"
            );
        }
        for version in ["SteamClient021", "SteamClient023"] {
            assert_eq!(
                getter(version, 12)(c"SteamController008"),
                object("SteamController008"),
                "{version}"
            );
        }
        for version in ["SteamClient018", "SteamClient019"] {
            assert_eq!(
                getter(version, 26)(c"SteamController007"),
                object("SteamController007"),
                "{version}"
            );
        }
    }

    #[test]
    fn get_app_id_answers_from_the_session() {
        session::set_for_test(Session {
            version: PROTOCOL_VERSION,
            app_id: 2_143_030,
        });
        for version in ["SteamUtils009", "SteamUtils010"] {
            let utils = object(version);
            // SAFETY: position 9 holds `get_app_id`.
            let app_id: extern "C" fn(*const Object) -> u32 =
                unsafe { std::mem::transmute(slot_of(version, 9)) };
            assert_eq!(app_id(utils.cast()), 2_143_030, "{version}");
        }
    }

    #[test]
    fn subscribed_maps_ownership_to_1_or_0_and_nothing_else() {
        use reborn_shim_protocol::{Response, UnavailableReason};
        assert_eq!(
            subscribed_answer(&Ok(Response::Ownership { owned: true })),
            Some(1)
        );
        assert_eq!(
            subscribed_answer(&Ok(Response::Ownership { owned: false })),
            Some(0)
        );
        for reason in [
            UnavailableReason::NotSignedIn,
            UnavailableReason::Offline,
            UnavailableReason::NotAllowed,
            UnavailableReason::TooLarge,
            UnavailableReason::NotReceived,
        ] {
            assert_eq!(
                subscribed_answer(&Ok(Response::Unavailable { reason })),
                None,
                "{reason:?}"
            );
        }
        assert_eq!(subscribed_answer(&Ok(Response::Accepted)), None);
        assert_eq!(
            subscribed_answer(&Err(session::RequestError::OutOfStep("test"))),
            None
        );
        assert_eq!(
            subscribed_answer(&Err(session::RequestError::TimedOut)),
            None
        );
        assert_eq!(
            subscribed_answer(&Err(session::RequestError::NoSession)),
            None
        );
    }

    #[test]
    fn apps_008_answers_only_positions_0_and_4() {
        let subscribed = is_subscribed as *const () as usize;
        let language = current_game_language as *const () as usize;
        assert_eq!(slot_of("STEAMAPPS_INTERFACE_VERSION008", 0), subscribed);
        assert_eq!(slot_of("STEAMAPPS_INTERFACE_VERSION008", 4), language);
        for position in (1..SLOTS).filter(|&position| position != 4) {
            let slot = slot_of("STEAMAPPS_INTERFACE_VERSION008", position);
            assert_ne!(slot, subscribed, "position {position}");
            assert_ne!(slot, language, "position {position}");
            assert_ne!(slot, 0, "position {position}");
        }
    }

    /// The tests that replace the shim's one link to `rebornd` take turns.
    static LINK_TESTS: Mutex<()> = Mutex::new(());

    /// A library in the temp folder with one game, `Game` of app 588430,
    /// whose manifest is `manifest`; returns the library and the path of
    /// the game's executable (not created).
    fn library_with(
        name: &str,
        manifest: Option<&str>,
    ) -> (std::path::PathBuf, std::path::PathBuf) {
        let library = std::env::temp_dir().join(format!(
            "reborn-shim-language-{name}-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&library);
        let game = library.join("steamapps").join("common").join("Game");
        std::fs::create_dir_all(&game).unwrap();
        if let Some(manifest) = manifest {
            std::fs::write(
                library.join("steamapps").join("appmanifest_588430.acf"),
                manifest,
            )
            .unwrap();
        }
        (library, game.join("bin").join("game.exe"))
    }

    fn manifest(app_id: u32, install_dir: &str, user_config: &str) -> String {
        format!(
            "\"AppState\"\n{{\n\t\"appid\"\t\t\"{app_id}\"\n\t\"installdir\"\t\t\"{install_dir}\"\n\t\"UserConfig\"\n\t{{\n{user_config}\t}}\n}}\n"
        )
    }

    #[test]
    fn game_language_is_the_manifest_language() {
        let text = manifest(588_430, "game", "\t\t\"language\"\t\t\"german\"\n");
        let (library, exe) = library_with("ok", Some(&text));
        assert_eq!(game_language(&exe, 588_430), Ok("german".to_owned()));
        let _ = std::fs::remove_dir_all(library);
    }

    #[test]
    fn game_language_is_never_made_up() {
        let language = "\t\t\"language\"\t\t\"german\"\n";
        let cases = [
            ("none", Some(manifest(588_430, "Game", ""))),
            ("other-app", Some(manifest(4_301_370, "Game", language))),
            ("other-dir", Some(manifest(588_430, "Other", language))),
            (
                "list",
                Some(manifest(
                    588_430,
                    "Game",
                    "\t\t\"language\"\t\t\"english,german\"\n",
                )),
            ),
            (
                "upper",
                Some(manifest(
                    588_430,
                    "Game",
                    "\t\t\"language\"\t\t\"German\"\n",
                )),
            ),
            ("broken", Some("\"AppState\"\n{\n".to_owned())),
            ("missing", None),
        ];
        for (name, text) in cases {
            let (library, exe) = library_with(name, text.as_deref());
            assert!(game_language(&exe, 588_430).is_err(), "{name}");
            let _ = std::fs::remove_dir_all(library);
        }
        let outside = std::env::temp_dir()
            .join("reborn-shim-no-library")
            .join("game.exe");
        assert_eq!(
            game_language(&outside, 588_430),
            Err("the game does not lie below steamapps/common".to_owned())
        );
    }

    #[test]
    fn is_subscribed_asks_rebornd_for_the_session_app() {
        use crate::session::fake::{Fake, Reply};
        use reborn_shim_protocol::{Request, Response};
        let _turn = LINK_TESTS
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        // The same app as `get_app_id_answers_from_the_session`: the
        // session is set once per test process.
        session::set_for_test(Session {
            version: PROTOCOL_VERSION,
            app_id: 2_143_030,
        });
        let fake = Fake::new(|message| match message.request {
            Request::AppOwnership { app_id: 2_143_030 } => {
                Some(Reply::Response(Response::Ownership { owned: true }))
            }
            Request::Hello { .. } => None,
            _ => Some(Reply::Broken),
        });
        let mut link = session::Link::new(fake.opener(), std::time::Duration::from_secs(30));
        assert!(matches!(link.start(), Ok(Some(_))));
        session::set_link_for_test(link);
        // SAFETY: position 0 holds `is_subscribed`, with this signature.
        let subscribed: extern "C" fn(*const Object) -> u8 =
            unsafe { std::mem::transmute(slot_of("STEAMAPPS_INTERFACE_VERSION008", 0)) };
        let apps = object("STEAMAPPS_INTERFACE_VERSION008");
        assert_eq!(subscribed(apps.cast()), 1);
        assert_eq!(
            fake.requests(),
            [[
                "{\"id\":2,\"request\":{\"type\":\"app_ownership\",\"app_id\":2143030}}
"
            ]]
        );
    }

    /// A made-up Steam ID, not anyone's (not even of an individual
    /// account's shape).
    const FAKE_STEAM_ID: u64 = 0x0123_4567_89ab_cdef;

    #[test]
    fn user_objects_answer_only_position_2() {
        let steam_id = get_steam_id as *const () as usize;
        for version in ["SteamUser020", "SteamUser021", "SteamUser023"] {
            assert_eq!(slot_of(version, 2), steam_id, "{version}");
            for position in (0..SLOTS).filter(|&p| p != 2) {
                let slot = slot_of(version, position);
                assert_ne!(slot, steam_id, "{version} {position} must stay a stop");
                assert_ne!(slot, 0, "{version} {position}");
            }
        }
        assert_ne!(object("SteamUser020"), object("SteamUser023"));
        assert_ne!(object("SteamUser020"), object("SteamUser021"));
        assert_ne!(object("SteamUser021"), object("SteamUser023"));
    }

    /// The getters hand the user objects out by text, at the positions
    /// `objects.md` recorded: 5 and 12 of `SteamClient020` and `023`. The
    /// getters of 018 and 019 hand out by text too (experiment 24); which
    /// of them Gravitas and Dark Deception use for `SteamUser020` is not
    /// written down, so position 5 here only shows the by-text rule.
    /// `SteamUser021`: Baldi's Basics Classic Remastered asked for it at
    /// `SteamClient020` position 5 (`objects.md`, stage 3), and in every
    /// recorded run of experiment 48's games that call came right before
    /// position 2 (`meanings.md`, experiment 48, "What is recorded").
    #[test]
    fn getters_hand_out_the_user_objects() {
        for (client, position, user) in [
            ("SteamClient020", 5, c"SteamUser020"),
            ("SteamClient020", 12, c"SteamUser020"),
            ("SteamClient020", 5, c"SteamUser021"),
            ("SteamClient023", 5, c"SteamUser023"),
            ("SteamClient023", 12, c"SteamUser023"),
            ("SteamClient018", 5, c"SteamUser020"),
            ("SteamClient019", 5, c"SteamUser020"),
        ] {
            // SAFETY: the position holds a per-interface getter with this
            // signature (`client_table`, `client_two_pipes`).
            let get: extern "C" fn(*const Object, i32, i32, *const c_char) -> *mut c_void =
                unsafe { std::mem::transmute(slot_of(client, position)) };
            let handed = get(object(client).cast(), 1, 1, user.as_ptr());
            let text = user.to_str().unwrap_or_default();
            assert_eq!(handed, object(text), "{client} {position}");
        }
    }

    #[test]
    fn steam_id_comes_only_from_rebornds_answer() {
        use reborn_shim_protocol::{Response, SteamId, UnavailableReason, Version};
        let answer = || {
            Ok(Response::SteamId {
                steam_id: SteamId::new(FAKE_STEAM_ID),
            })
        };
        assert_eq!(steam_id_for(PROTOCOL_VERSION, answer), Ok(FAKE_STEAM_ID));
        // A 0.5 daemon is not asked at all.
        let older = Version { major: 0, minor: 5 };
        let why = steam_id_for(older, || panic!("a 0.5 daemon must not be asked"));
        assert_eq!(
            why,
            Err("rebornd speaks protocol 0.5, the Steam ID needs 0.6".to_owned())
        );
        for reason in [
            UnavailableReason::NotSignedIn,
            UnavailableReason::Offline,
            UnavailableReason::NotAllowed,
            UnavailableReason::TooLarge,
            UnavailableReason::NotReceived,
        ] {
            assert!(
                steam_id_for(PROTOCOL_VERSION, || Ok(Response::Unavailable { reason })).is_err(),
                "{reason:?}"
            );
        }
        for response in [
            Response::Accepted,
            Response::Ownership { owned: true },
            Response::SteamIdCompared { matches: true },
        ] {
            assert!(steam_id_for(PROTOCOL_VERSION, || Ok(response.clone())).is_err());
        }
        for error in [
            session::RequestError::TimedOut,
            session::RequestError::NoSession,
            session::RequestError::OutOfStep("test"),
        ] {
            let why = steam_id_for(PROTOCOL_VERSION, || Err(error));
            assert!(why.is_err());
        }
    }

    /// The recorded shape: `rdx` points to 8 bytes on the caller's stack,
    /// the result is that address, and the bytes there are the ID as a
    /// little-endian 64-bit number (experiments 38 and 48).
    #[test]
    fn get_steam_id_writes_rebornds_id_where_rdx_points_and_returns_it() {
        use crate::session::fake::{Fake, Reply};
        use reborn_shim_protocol::{Request, Response, SteamId};
        let _turn = LINK_TESTS
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        // The same session as the other tests: it is set once per process.
        session::set_for_test(Session {
            version: PROTOCOL_VERSION,
            app_id: 2_143_030,
        });
        let fake = Fake::new(|message| match message.request {
            Request::SteamId => Some(Reply::Response(Response::SteamId {
                steam_id: SteamId::new(FAKE_STEAM_ID),
            })),
            Request::Hello { .. } => None,
            _ => Some(Reply::Broken),
        });
        let mut link = session::Link::new(fake.opener(), std::time::Duration::from_secs(30));
        assert!(matches!(link.start(), Ok(Some(_))));
        session::set_link_for_test(link);
        for version in ["SteamUser020", "SteamUser021", "SteamUser023"] {
            // SAFETY: position 2 holds `get_steam_id`, with this signature.
            let get: extern "C" fn(*const Object, *mut u64) -> *mut u64 =
                unsafe { std::mem::transmute(slot_of(version, 2)) };
            let mut slot = 0xeeee_eeee_eeee_eeee_u64;
            let out: *mut u64 = &mut slot;
            let result = get(object(version).cast(), out);
            assert_eq!(result, out, "{version}: the result is the address rdx held");
            assert_eq!(slot.to_le_bytes(), FAKE_STEAM_ID.to_le_bytes(), "{version}");
        }
        assert_eq!(
            fake.requests(),
            [[
                "{\"id\":2,\"request\":{\"type\":\"steam_id\"}}\n",
                "{\"id\":3,\"request\":{\"type\":\"steam_id\"}}\n",
                "{\"id\":4,\"request\":{\"type\":\"steam_id\"}}\n",
            ]],
            "asked per call, never cached"
        );
    }
}
