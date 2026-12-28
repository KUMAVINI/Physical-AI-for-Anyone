//! What Python calls, see robots/fast.py. A mistake in here ends one call and never the whole program.
mod learn;
mod noise;
mod pictures;

use std::ffi::{c_char, CStr};
use std::panic::catch_unwind;
use std::slice::{from_raw_parts, from_raw_parts_mut};

/// Threads for one job. Two cores stay free for the robot and for the window.
pub fn helpers() -> usize {
    std::thread::available_parallelism().map_or(1, |n| n.get().saturating_sub(2).clamp(1, 12))
}

/// Draws the surface with this name. `size` receives its width, its height and 1 if it has bumps. Without `out` nothing
/// else happens. Otherwise `out` receives the colours, and with bumps also the slopes and the roughness, 3 bytes a point.
///
/// # Safety
/// `name` ends with a zero, `size` has room for 3 numbers and `out` for all the bytes.
#[no_mangle]
pub unsafe extern "C" fn picture(name: *const c_char, size: *mut u32, out: *mut u8) -> bool {
    let (Ok(name), size) = (CStr::from_ptr(name).to_str(), from_raw_parts_mut(size, 3)) else { return false };
    let Some((wide, high, bumpy)) = pictures::size(name) else { return false };
    size.copy_from_slice(&[wide as u32, high as u32, bumpy as u32]);
    if out.is_null() {
        return true;
    }
    let bytes = from_raw_parts_mut(out, wide * high * 3 * if bumpy { 3 } else { 1 });
    catch_unwind(std::panic::AssertUnwindSafe(|| pictures::draw(name, bytes))).is_ok()
}

/// Trains `nets` networks side by side. `sizes` are the numbers in each of the `count` layers, `seen` and `done` hold `rows`
/// moments. `out` receives all weights, and `progress` is filled meanwhile: part done, first and last mistake.
///
/// # Safety
/// All arrays have the lengths that follow from these numbers.
#[no_mangle]
pub unsafe extern "C" fn train(
    seen: *const f32, done: *const f32, rows: usize, sizes: *const u32, count: usize, nets: usize, steps: usize,
    out: *mut f32, progress: *mut f32,
) -> bool {
    let sizes: Vec<usize> = from_raw_parts(sizes, count).iter().map(|&n| n as usize).collect();
    let (seen, done) = (from_raw_parts(seen, rows * sizes[0]), from_raw_parts(done, rows * sizes[count - 1]));
    let out = from_raw_parts_mut(out, nets * learn::weights(&sizes));
    let progress = learn::Progress(progress);
    catch_unwind(std::panic::AssertUnwindSafe(|| learn::train(seen, done, &sizes, steps, out, &progress))).is_ok()
}
