//! What grass, wood, cloth or cardboard look like. There are no picture files: every surface is drawn point by point as
//! soon as a map needs it, and repeats without a seam. The first line of a picture is its upper edge.
use crate::noise::{dice, rows, Clouds};
use std::f32::consts::{PI, TAU};

type Colour = [f32; 3];

/// One point: its colour, how high it is and how rough, all from 0 to 1.
#[derive(Clone, Copy, Default)]
struct Point {
    colour: Colour,
    height: f32,
    rough: f32,
}

fn mix(part: f32, first: Colour, second: Colour) -> Colour {
    std::array::from_fn(|k| first[k] + part * (second[k] - first[k]))
}

fn shade(colour: Colour, part: f32) -> Colour {
    colour.map(|c| c * part)
}

fn grey(level: f32) -> Colour {
    [level; 3]
}

/// 0 below `low`, 1 above `high`, and a smooth way between them.
fn soft(value: f32, low: f32, high: f32) -> f32 {
    let part = ((value - low) / (high - low)).clamp(0., 1.);
    part * part * (3. - 2. * part)
}

/// How far it is to the next edge of a field from 0 to 1.
fn rim(v: f32) -> f32 {
    v.min(1. - v)
}

/// Width, height, and whether it has bumps.
pub fn size(name: &str) -> Option<(usize, usize, bool)> {
    Some(match name.split(' ').next()? {
        "grass" | "oak" | "concrete" | "carpet" | "tiles" => (1024, 1024, true),
        "chalk" | "cloth" | "pile" | "panel" | "shutter" => (512, 512, true),
        "pine" | "beech" | "walnut" | "plaster" | "dust" => (512, 512, false),
        "carton" => (1024, 512, false),
        "crowd" => (2048, 128, false),
        "board" => (2048, 128, false),
        "sign" | "dock" | "exit" | "hazard" => (256, 256, false),
        "art" => (512, 384, false),
        "film" => (512, 288, false),
        "sky" => (512, 3072, false),
        _ => return None,
    })
}

pub fn draw(name: &str, out: &mut [u8]) {
    let (kind, more) = name.split_once(' ').unwrap_or((name, ""));
    let number = more.parse().unwrap_or(0);
    match kind {
        "grass" => grass(name, out),
        "chalk" => chalk(name, out),
        "oak" => planks(name, out),
        "pine" => wood(name, out, [0.60, 0.46, 0.30], [0.84, 0.71, 0.53]),
        "beech" => wood(name, out, [0.55, 0.41, 0.28], [0.74, 0.60, 0.45]),
        "walnut" => wood(name, out, [0.24, 0.16, 0.11], [0.42, 0.30, 0.21]),
        "tiles" => tiles(name, out),
        "concrete" => concrete(name, out),
        "plaster" => plaster(name, out),
        "cloth" => cloth(name, out),
        "pile" => pile(name, out),
        "carpet" => carpet(name, out),
        "carton" => carton(name, out),
        "dust" => dust(name, out),
        "panel" => ribs(name, out, 4., 2.5, false),
        "shutter" => ribs(name, out, 5., 1.2, true),
        "crowd" => crowd(name, out, number),
        "board" => board(name, out),
        "sign" => sign(name, out, more, [0.96, 0.78, 0.10], [0.08, 0.08, 0.08]),
        "dock" => sign(name, out, more, [0.12, 0.24, 0.48], [0.96, 0.97, 1.00]),
        "exit" => sign(name, out, "EXIT", [0.02, 0.42, 0.20], [0.92, 1.00, 0.94]),
        "hazard" => hazard(name, out),
        "art" => art(name, out, number),
        "film" => film(name, out),
        _ if more.is_empty() || more == "city" => sky(name, out, more == "city"),
        _ => around(name, out, more),
    }
}

/// Asks `work` for every point and writes the colours. With `bumps` the slopes and the roughness follow them, in the form
/// that graphics cards want to have.
fn paint(name: &str, out: &mut [u8], bumps: f32, work: impl Fn(f32, f32) -> Point + Sync) {
    let (wide, high, bumpy) = size(name).unwrap();
    let byte = |value: f32| (value.clamp(0., 1.) * 255. + 0.5) as u8;
    let mut points = vec![Point::default(); wide * high];
    rows(&mut points, wide, |i, line| {
        for (j, point) in line.iter_mut().enumerate() {
            *point = work((j as f32 + 0.5) / wide as f32, (i as f32 + 0.5) / high as f32);
        }
    });
    let (colours, rest) = out.split_at_mut(3 * wide * high);
    rows(colours, 3 * wide, |i, line| {
        for (j, spot) in line.chunks_mut(3).enumerate() {
            spot.copy_from_slice(&points[i * wide + j].colour.map(byte));
        }
    });
    if bumpy {
        let (slopes, surface) = rest.split_at_mut(3 * wide * high);
        rows(slopes, 3 * wide, |i, line| {
            let height = |i: usize, j: usize| points[i % high * wide + j % wide].height;
            for (j, spot) in line.chunks_mut(3).enumerate() {
                let x = (height(i, j + wide - 1) - height(i, j + 1)) * bumps;
                let y = (height(i + high - 1, j) - height(i + 1, j)) * bumps; // the renderer counts downwards
                let long = (x * x + y * y + 1.).sqrt();
                spot.copy_from_slice(&[x / long, y / long, 1. / long].map(|v| byte(v / 2. + 0.5)));
            }
        });
        rows(surface, 3 * wide, |i, line| {
            for (j, spot) in line.chunks_mut(3).enumerate() {
                spot.copy_from_slice(&[255, byte(points[i * wide + j].rough), 255]);
            }
        });
    }
}

// Outside

fn grass(name: &str, out: &mut [u8]) {
    let (blades, wide) = (Clouds::new(1024, 0.5, 5., 1), Clouds::new(1024, 1.7, 1., 3));
    paint(name, out, 1.6, |x, y| {
        let blade = 0.5 * blades.both(x, y).0 + 0.5 * blades.both(y, x).1;
        let mown = if (x * TAU).sin() > 0. { 1.10 } else { 0.90 };
        let colour = mix(soft(blade, 0.20, 0.85), [0.21, 0.32, 0.12], [0.48, 0.60, 0.29]);
        Point { colour: shade(colour, mown * (0.86 + 0.28 * wide.at(x, y))), height: blade, rough: 0.72 + 0.25 * blade }
    });
}

/// White lines on grass.
fn chalk(name: &str, out: &mut [u8]) {
    let blades = Clouds::new(512, 0.5, 5., 1);
    paint(name, out, 0.5, |x, y| {
        let blade = 0.5 * blades.both(x, y).0 + 0.5 * blades.both(y, x).1;
        Point { colour: mix(soft(blade, 0.14, 0.34), [0.50, 0.58, 0.38], [0.95, 0.95, 0.92]), height: blade, rough: 0.9 }
    });
}

/// People on their seats, 32 in a row.
fn crowd(name: &str, out: &mut [u8], number: u64) {
    const SHIRTS: [Colour; 7] = [[0.80, 0.12, 0.12], [0.92, 0.92, 0.92], [0.15, 0.25, 0.60], [0.95, 0.75, 0.15], [0.12, 0.13, 0.16], [0.80, 0.12, 0.12], [0.55, 0.60, 0.66]];
    paint(name, out, 0., |x, y| {
        let seat = (x * 32.) as usize;
        let chance = |k: usize| dice(number + 30, seat, k);
        let (u, v) = (x * 32. % 1. - 0.5 + 0.14 * (chance(0) - 0.5), y + 0.11 * (chance(1) - 0.5));
        let light = 1.12 - 0.5 * v - 0.5 * u.abs();
        let chair = if v > 0.40 && u.abs() < 0.44 { shade([0.20, 0.32, 0.56], 1.2 - 0.7 * v) } else { shade([0.10, 0.13, 0.20], 1.1 - 0.7 * v) };
        let head = (u / 0.125).powi(2) + ((v - 0.28) / 0.135).powi(2) < 1.;
        let body = v > 0.42 && u.abs() < 0.33 * soft(v, 0.40, 0.62).sqrt();
        let arms = chance(2) < 0.16 && (u.abs() - 0.35).abs() < 0.05 && v > 0.10 && v < 0.58;
        let colour = if chance(3) > 0.91 {
            chair
        } else if head && v < 0.25 + 0.25 * u.abs() {
            shade(mix(chance(4).powi(3), [0.07, 0.05, 0.04], [0.55, 0.40, 0.22]), light)
        } else if head {
            shade(mix(chance(5).powi(2), [0.93, 0.74, 0.60], [0.38, 0.24, 0.16]), light)
        } else if body || arms {
            shade(SHIRTS[(chance(6) * 7.) as usize], light * (0.78 + 0.32 * chance(7)))
        } else {
            chair
        };
        Point { colour, ..Default::default() }
    });
}

/// The direction of a point on six sides of a cube, one below the other: right, left, up, down, front and back.
fn way(x: f32, y: f32) -> (f32, f32, f32) {
    let side = (y * 6.) as usize;
    let (a, b) = (x * 2. - 1., (y * 6. - side as f32) * 2. - 1.);
    let (x, up, z) = [(1., -b, -a), (-1., -b, a), (a, 1., b), (a, -1., -b), (a, -b, 1.), (-a, -b, -1.)][side];
    let long = f32::sqrt(x * x + up * up + z * z);
    (x / long, up / long, z / long)
}

/// Not to be looked at: the light that comes from all sides of a room, and what shines back from smooth things.
fn around(name: &str, out: &mut [u8], kind: &str) {
    paint(name, out, 0., |x, y| {
        let (x, up, z) = way(x, y);
        let lamp = |every: f32, wide: f32| up > 0.25 && ((z / up / every).rem_euclid(1.) - 0.5).abs() < wide;
        let colour = match kind {
            "room" if up > 0. => mix(soft(x, 0.45, 0.75) * soft(0.7 - z.abs(), 0., 0.2), mix(up, [0.80, 0.77, 0.72], [0.97, 0.95, 0.92]), [1., 1., 1.]),
            "room" => mix(-up, [0.86, 0.84, 0.80], [0.90, 0.86, 0.80]),
            "hall" if lamp(0.9, 0.09) => [1., 1., 0.98],
            "hall" if up > 0. => mix(up, [0.74, 0.76, 0.78], [0.58, 0.60, 0.62]),
            "hall" => mix(-up, [0.60, 0.61, 0.62], [0.44, 0.44, 0.44]),
            _ => mix(soft(up, 0., 0.7), [0.47, 0.48, 0.52], [0.27, 0.29, 0.35]),
        };
        Point { colour, ..Default::default() }
    });
}

/// Clouds, and the houses of a city if there should be some.
fn sky(name: &str, out: &mut [u8], city: bool) {
    let cover = Clouds::new(1024, 1.6, 1., 25);
    let (top, low, ground): (Colour, Colour, Colour) = ([0.30, 0.52, 0.86], [0.80, 0.89, 0.97], [0.62, 0.66, 0.68]);
    paint(name, out, 0., |x, y| {
        let (x, up, z) = way(x, y);
        let far = up.max(0.03) * 7.;
        let cloud = cover.at(x / far, z / far);
        let white = soft(cloud, 0.50, 0.74) * soft(up, 0.03, 0.22);
        let mut colour = mix(soft(up, 0., 0.75).powf(0.6), low, top);
        colour = mix(white, colour, mix(soft(cloud, 0.55, 0.9), [0.86, 0.89, 0.94], [1., 1., 1.]));
        if city {
            let turn = z.atan2(x) / PI * 60.;
            for haze in [0.62, 0.38] {
                let house = (turn * (1.6 - haze)).floor() as i64 as usize;
                let roof = (0.02 + (0.08 + 0.10 * haze) * dice(27, house, 0)) * if dice(27, house, 1) < 0.8 { 1. } else { 0. };
                let window = (up * 160.).rem_euclid(1.) < 0.5 && (turn * 9.).rem_euclid(1.) < 0.6;
                let front = mix(if window { 0.35 } else { 0. }, [0.62, 0.64, 0.67], [0.42, 0.47, 0.54]);
                colour = mix(soft(roof - up, 0., 0.004), colour, mix(haze, front, low));
            }
        }
        if up < if city { -0.02 } else { 0. } {
            colour = mix(soft(-up, 0., 0.1), low, ground);
        }
        Point { colour, ..Default::default() }
    });
}

// Wood, stone and walls

fn grain(clouds: &Clouds, fine: &Clouds, x: f32, y: f32, rings: f32) -> (f32, f32) {
    let (soft, sharp) = (clouds.at(x, y), fine.at(x, y));
    let ring = 0.5 + 0.5 * (soft * rings).sin();
    (0.45 * soft + 0.30 * ring + 0.25 * sharp, 0.5 * sharp + 0.3 * ring)
}

/// One piece of wood with its grain to the right.
fn wood(name: &str, out: &mut [u8], dark: Colour, light: Colour) {
    let (clouds, fine) = (Clouds::new(512, 1.3, 14., 5), Clouds::new(512, 0.4, 40., 6));
    paint(name, out, 0., |x, y| Point { colour: mix(grain(&clouds, &fine, x, y, 40.).0, dark, light), ..Default::default() });
}

/// A floor of oak boards.
fn planks(name: &str, out: &mut [u8]) {
    let (clouds, fine) = (Clouds::new(1024, 1.3, 14., 5), Clouds::new(1024, 0.4, 40., 6));
    paint(name, out, 0.9, |x, y| {
        let row = (y * 10.) as usize;
        let along = x * 2. + dice(4, row, 0);
        let board = along as usize % 2;
        let (a, b) = (dice(4, row, 1 + board), dice(4, row, 3 + board));
        let (part, height) = grain(&clouds, &fine, x + a, y + b, 46.);
        let joint = soft((rim(y * 10. % 1.) / 10.).min(rim(along % 1.) / 2.), 0.0004, 0.0022);
        let colour = shade(mix(part, [0.56, 0.42, 0.29], [0.78, 0.64, 0.48]), (0.93 + 0.14 * dice(4, row, 5 + board)) * (0.55 + 0.45 * joint));
        Point { colour, height: joint * 0.8 + 0.25 * height, rough: 0.40 + 0.16 * fine.at(x, y) + 0.3 * (1. - joint) }
    });
}

/// The floor of the empty room, half a metre each.
fn tiles(name: &str, out: &mut [u8]) {
    let fine = Clouds::new(1024, 0.6, 1., 28);
    paint(name, out, 0.5, |x, y| {
        let (fine, dark) = (fine.at(x, y), ((x * 2.) as usize + (y * 2.) as usize) % 2);
        let joint = soft(rim(x * 2. % 1.).min(rim(y * 2. % 1.)), 0.003, 0.006);
        let colour = shade(mix(dark as f32, [0.25, 0.275, 0.33], [0.215, 0.235, 0.285]), 0.94 + 0.12 * fine);
        Point { colour: mix(joint, [0.40, 0.44, 0.52], colour), height: joint + 0.1 * fine, rough: 0.42 + 0.2 * fine }
    });
}

fn concrete(name: &str, out: &mut [u8]) {
    let (spots, stains, fine) = (Clouds::new(1024, 1.4, 1., 7), Clouds::new(1024, 2.3, 1., 8), Clouds::new(1024, 0.35, 1., 9));
    paint(name, out, 0.6, |x, y| {
        let (spot, stain, fine) = (spots.at(x, y), stains.at(x, y), fine.at(x, y));
        let (joint, pore) = (soft(rim(x).min(rim(y)), 0.0006, 0.0016), soft(fine, 0.05, 0.2));
        let level = (0.56 + 0.10 * (spot - 0.5) + 0.14 * (stain - 0.5) + 0.06 * (fine - 0.5)) * (0.45 + 0.55 * joint) * (0.85 + 0.15 * pore);
        Point { colour: [level * 1.01, level, level * 0.97], height: joint + 0.1 * fine + 0.1 * pore, rough: 0.30 + 0.3 * stain + 0.1 * fine }
    });
}

fn plaster(name: &str, out: &mut [u8]) {
    let (fine, wide) = (Clouds::new(512, 0.9, 1., 10), Clouds::new(512, 2., 1., 11));
    paint(name, out, 0., |x, y| Point {
        colour: grey(0.95 + 0.02 * (wide.at(x, y) - 0.5) + 0.02 * (fine.at(x, y) - 0.5)),
        ..Default::default()
    });
}

/// Bent sheet metal.
fn ribs(name: &str, out: &mut [u8], count: f32, sharp: f32, lying: bool) {
    let dirt = Clouds::new(512, 1.8, 1., 21);
    paint(name, out, 5., |x, y| {
        let height = (((if lying { y } else { x }) * TAU * count).sin() * sharp).tanh() / 2. + 0.5;
        Point { colour: grey(0.90 + 0.05 * (dirt.at(x, y) - 0.5) - 0.10 * (1. - height)), height, rough: 0.45 }
    });
}

/// For painted metal and plastic: almost even, so that any colour can lie on it.
fn dust(name: &str, out: &mut [u8]) {
    let spots = Clouds::new(512, 1.7, 1., 20);
    paint(name, out, 0., |x, y| Point { colour: grey(0.95 + 0.06 * (spots.at(x, y) - 0.5)), ..Default::default() });
}

// Cloth

fn cloth(name: &str, out: &mut [u8]) {
    let (fuzz, wide) = (Clouds::new(512, 0.5, 1., 12), Clouds::new(512, 1.6, 1., 13));
    paint(name, out, 0.35, |x, y| {
        let over = (x * PI * 32.).sin() * (y * PI * 32.).sin() > 0.;
        let height = 0.75 * ((if over { x } else { y }) * PI * 64.).sin().powi(2) + 0.25 * fuzz.at(x, y);
        Point { colour: grey(0.74 + 0.26 * height * (0.75 + 0.5 * wide.at(x, y))), height, rough: 0.95 }
    });
}

/// The short loops of a carpet.
fn pile(name: &str, out: &mut [u8]) {
    let (fine, wide) = (Clouds::new(512, 0.25, 1., 14), Clouds::new(512, 1., 1., 15));
    paint(name, out, 0.9, |x, y| {
        let height = 0.6 * fine.at(x, y) + 0.4 * wide.at(x, y);
        Point { colour: grey(0.72 + 0.32 * height), height, rough: 0.97 }
    });
}

/// A woven rug, the whole of it.
fn carpet(name: &str, out: &mut [u8]) {
    const CREAM: Colour = [0.88, 0.85, 0.78];
    const SLATE: Colour = [0.46, 0.50, 0.53];
    let fine = Clouds::new(1024, 0.25, 1., 22);
    paint(name, out, 0.7, |x, y| {
        let stitch = |v: f32| ((v * 128.).floor() / 128. * 6. % 1. - 0.5).abs();
        let diamond = (stitch(x) + stitch(y) - 0.36).abs();
        let edge = 1. - 2. * rim(x).min(rim(y));
        let colour = if edge > 0.86 && edge < 0.90 {
            SLATE
        } else if edge >= 0.90 {
            CREAM
        } else if diamond < 0.07 {
            SLATE
        } else if diamond > 0.27 {
            [0.76, 0.56, 0.42]
        } else {
            [0.86, 0.82, 0.74]
        };
        let height = 0.6 * fine.at(x, y) + 0.4 * ((x * PI * 256.).sin() * (y * PI * 256.).sin()).abs();
        Point { colour: shade(colour, 0.78 + 0.32 * height), height, rough: 0.97 }
    });
}

// Printed things

/// The left half shows a side of a box, the right half its top.
fn carton(name: &str, out: &mut [u8]) {
    const INK: Colour = [0.25, 0.15, 0.09];
    let (fibre, spots) = (Clouds::new(512, 0.6, 6., 16), Clouds::new(512, 1.6, 1., 17));
    paint(name, out, 0., |x, y| {
        let (u, top, fibre, spot) = (x * 2. % 1., x >= 0.5, fibre.at(x, y), spots.at(x, y));
        let within = |v: f32, a: f32, b: f32| v > a && v < b;
        let edge = soft(rim(u).min(rim(y)), 0., 0.035);
        let tape = (u - 0.5).abs() < 0.055 && (top || y < 0.16 || y > 0.9);
        let label = !top && within(u, 0.56, 0.90) && within(y, 0.52, 0.84);
        let bars = label && within(u, 0.60, 0.86) && within(y, 0.56, 0.68) && dice(18, (x * 96.) as usize, 0) > 0.48;
        let words = label && u > 0.60 && u < 0.60 + 0.22 * (0.6 + 0.4 * ((y * 40.).floor() * 5.).sin()) && within(y, 0.71, 0.81) && y * 40. % 1. < 0.45;
        let arrow = |middle: f32| within(y, 0.56, 0.78) && (u - middle).abs() < if y < 0.66 { (y - 0.56) * 0.55 } else { 0.016 };
        let printed = !top && (arrow(0.14) || arrow(0.30) || within(u, 0.08, 0.36) && within(y, 0.81, 0.825));
        let mut colour = shade(mix(0.5 * fibre + 0.5 * spot, [0.67, 0.53, 0.38], [0.82, 0.69, 0.53]), (0.96 + 0.04 * (x * PI * 512.).sin()) * (0.74 + 0.26 * edge));
        if tape {
            colour = mix(spot, [0.80, 0.68, 0.51], [0.88, 0.77, 0.60]);
        }
        if top && (u - 0.5).abs() < 0.003 {
            colour = shade(colour, 0.6);
        }
        if label {
            colour = if bars || words { grey(0.10) } else { grey(0.93) };
        }
        if printed {
            colour = INK;
        }
        Point { colour, ..Default::default() }
    });
}

/// 5 points wide and 7 high, one number for each line.
fn letter(c: char) -> [u8; 7] {
    match c {
        'A' => [14, 17, 17, 31, 17, 17, 17],
        'B' => [30, 17, 17, 30, 17, 17, 30],
        'C' => [14, 17, 16, 16, 16, 17, 14],
        'E' => [31, 16, 16, 30, 16, 16, 31],
        'G' => [14, 17, 16, 23, 17, 17, 14],
        'H' => [17, 17, 17, 31, 17, 17, 17],
        'I' => [14, 4, 4, 4, 4, 4, 14],
        'L' => [16, 16, 16, 16, 16, 16, 31],
        'O' => [14, 17, 17, 17, 17, 17, 14],
        'P' => [30, 17, 17, 30, 16, 16, 16],
        'R' => [30, 17, 17, 30, 20, 18, 17],
        'S' => [15, 16, 16, 14, 1, 1, 30],
        'T' => [31, 4, 4, 4, 4, 4, 4],
        'X' => [17, 17, 10, 4, 10, 17, 17],
        'Y' => [17, 17, 10, 4, 4, 4, 4],
        '1' => [4, 12, 4, 4, 4, 4, 14],
        '2' => [14, 17, 1, 2, 4, 8, 31],
        '3' => [31, 2, 4, 2, 1, 17, 14],
        _ => [0; 7],
    }
}

/// 1 inside of the letters and 0 outside. The text fills the field from 0 to 1.
fn text(words: &str, x: f32, y: f32) -> f32 {
    let dot = |i: i32, j: i32| -> f32 {
        let Some(c) = words.chars().nth((j.max(0) / 6) as usize) else { return 0. };
        let inside = (0..7).contains(&i) && j >= 0 && j % 6 < 5;
        if inside { (letter(c)[i as usize] >> (4 - j % 6) & 1) as f32 } else { 0. }
    };
    let (a, b) = (y * 7. - 0.5, x * (words.len() * 6 - 1) as f32 - 0.5);
    let (i, j) = (a.floor(), b.floor());
    let (p, q) = (a - i, b - j);
    let (i, j) = (i as i32, j as i32);
    let sum = (dot(i, j) * (1. - q) + dot(i, j + 1) * q) * (1. - p) + (dot(i + 1, j) * (1. - q) + dot(i + 1, j + 1) * q) * p;
    soft(sum, 0.30, 0.46)
}

/// Advertising around the pitch.
fn board(name: &str, out: &mut [u8]) {
    const PARTS: [(&str, Colour, Colour); 4] = [
        ("HELLO ROBOT", [0.05, 0.16, 0.42], [0.96, 0.97, 1.00]),
        ("PHYSICAL AI", [0.95, 0.96, 0.97], [0.05, 0.16, 0.42]),
        ("LET IT PLAY", [0.80, 0.14, 0.13], [1.00, 0.97, 0.92]),
        ("ROBOT CITY", [0.98, 0.78, 0.16], [0.10, 0.10, 0.12]),
    ];
    paint(name, out, 0., |x, y| {
        let (words, back, front) = PARTS[(x * 4.) as usize];
        let wide = words.len() as f32 * 0.066;
        let part = text(words, (x * 4. % 1. - 0.5) / wide + 0.5, (y - 0.5) / 0.52 + 0.5);
        Point { colour: mix(part, back, front), ..Default::default() }
    });
}

fn sign(name: &str, out: &mut [u8], words: &str, back: Colour, front: Colour) {
    let (wide, high) = ((words.len() as f32 * 0.30).min(0.84), if words.len() < 3 { 0.58 } else { 0.34 });
    paint(name, out, 0., |x, y| {
        let part = text(words, (x - 0.5) / wide + 0.5, (y - 0.5) / high + 0.5);
        Point { colour: mix(if rim(x).min(rim(y)) < 0.045 { 1. } else { part }, back, front), ..Default::default() }
    });
}

fn hazard(name: &str, out: &mut [u8]) {
    paint(name, out, 0., |x, y| Point {
        colour: mix(soft(((x + y) * 4. * PI).sin(), -0.06, 0.06), [0.07, 0.07, 0.07], [0.96, 0.74, 0.08]),
        ..Default::default()
    });
}

/// Hills in the evening, in a few calm colours.
fn art(name: &str, out: &mut [u8], number: u64) {
    let paper = Clouds::new(512, 0.8, 1., 23);
    let (tones, sun): ([Colour; 4], Colour) = if number == 1 {
        ([[0.93, 0.86, 0.76], [0.86, 0.66, 0.50], [0.55, 0.52, 0.50], [0.28, 0.36, 0.40]], [0.90, 0.52, 0.34])
    } else {
        ([[0.90, 0.90, 0.86], [0.72, 0.78, 0.74], [0.42, 0.55, 0.54], [0.18, 0.30, 0.35]], [0.95, 0.80, 0.52])
    };
    paint(name, out, 0., |x, y| {
        let mut colour = if ((x - 0.68) * 1.33).hypot(y - 0.30) < 0.11 { sun } else { tones[0] };
        for k in 0..3 {
            let (a, b) = (dice(number + 40, k, 0) * TAU, dice(number + 40, k, 1) * TAU);
            if y > 0.48 + 0.15 * k as f32 + 0.07 * (x * (5 - k) as f32 + a).sin() + 0.03 * (x * 13. + b).sin() {
                colour = tones[k + 1];
            }
        }
        Point { colour: shade(colour, 0.95 + 0.08 * paper.at(x, y)), ..Default::default() }
    });
}

/// What the television shows: the sea at sunset.
fn film(name: &str, out: &mut [u8]) {
    let waves = Clouds::new(512, 1.1, 7., 24);
    paint(name, out, 0., |x, y| {
        let glow = (-((x - 0.5).powi(2) * 3. + (y - 0.5).powi(2) * 9.) * 9.).exp();
        let mut colour = if y < 0.55 {
            mix(soft(y, 0., 0.55), [0.10, 0.16, 0.38], [0.98, 0.62, 0.36])
        } else {
            mix(soft(waves.at(x, y) * (1.4 - (x - 0.5).abs() * 2.), 0.45, 0.95), [0.05, 0.12, 0.24], [0.98, 0.66, 0.40])
        };
        if y < 0.55 && ((x - 0.5) * 1.78).hypot(y - 0.46) < 0.07 {
            colour = [1., 0.93, 0.75];
        }
        Point { colour: [colour[0] + glow * 0.5, colour[1] + glow * 0.3, colour[2] + glow * 0.1], ..Default::default() }
    });
}
