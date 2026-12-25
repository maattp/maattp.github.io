// How ordinary houses really look, where someone has seen them from the road: [x, z, wall, storeys, trim], x and z the middle of its largest wing in the survey. houses.js draws its walls by chance from the years a house was built in; a house in this list takes these instead.
// Formosa (Street View, autumn 2024). Wall, storeys and trim are read by houses.js; the words behind each line (roof, porch, extras) are for people, the roof colour comes from the aerial photo anyway. Colours are judged by eye. A house that was blurred, or not seen, is not in the list.
import { K } from './city.js';
const Y = ['yellowBrick', [.49, .41, .27]], BT = ['yellowBrick', [.42, .36, .28]], OR = ['redBrick', [.36, .17, .105]], RB = ['redBrick', [.26, .14, .10]], W = ['siding', [.68, .67, .64]], CR = ['siding', [.57, .52, .42]], LG = ['siding', [.45, .45, .44]], GB = ['siding', [.43, .39, .33]], TP = ['siding', [.36, .32, .26]], PG = ['siding', [.45, .50, .42]], GN = ['siding', [.17, .25, .17]], LB = ['siding', [.44, .50, .55]], BG = ['siding', [.26, .30, .34]];
const TRIM = { white: [.70, .70, .68], brown: [.13, .085, .06], dark: [.045, .045, .048], yellow: [.60, .50, .20] };
const L = [
  [-14918, 8896, Y, 2, 'white'],            // brown shingle, hip; cornice brackets, arched windows, wing on the south
  [-14914, 8932, W, 1, 'white'],            // brown shingle; red brick below the windows
  [-14909, 8952, Y, 1.5, 'white'],          // grey-green shingle; hipped porch, white posts
  [-14906, 8988, OR, 1, 'white'],           // brown shingle; carport under the gable
  [-14905, 9017, CR, 2, 'white'],           // brown metal; two storeys seen, eave measured 3.1: look at the roof data
  [-14981, 8893, W, 1, 'white'],            // grey shingle
  [-14971, 8921, W, 1, 'white'],            // grey shingle; garage north
  [-14967, 8949, BT, 1, 'white'],           // brown shingle, hip; chimney, garage
  [-14961, 8982, OR, 1, 'white'],           // brown shingle
  [-14954, 9004, LG, 1, 'white'],           // grey shingle; small porch
  [-14951, 9024, BT, 1, 'white'],           // brown shingle; white gable, dark garage door
  [-14944, 9043, PG, 1, 'white'],           // grey shingle, hip; deck; dormer
  [-14972, 9091, RB, 1, 'brown'],           // brown shingle; far back on its drive
  [-14942, 9120, RB, 1, 'white'],           // brown shingle
  [-14861, 9464, CR, 2, 'white'],           // brown shingle, hip; brown porch; garage for two on the south
  [-14812, 9469, BT, 1.5, 'white'],         // brown metal, gambrel; open porch; stucco
  [-14810, 9492, LB, 1.5, 'white'],         // grey metal, gambrel; almost white
  [-14809, 9521, W, 1.5, 'white'],          // grey shingle; porch round the corner; dormer
  [-14794, 9580, Y, 2, 'white'],            // brown shingle; white porch; garage north
  [-14796, 9603, TP, 1.5, 'white'],         // dark shingle; closed lean-to in front
  [-14794, 9622, Y, 1.5, 'white'],          // brown shingle; cream sun porch; gable to the north, dark garage
  [-14790, 9640, LB, 1.5, 'white'],         // dark shingle; glazed veranda of ten windows
  [-14775, 9681, OR, 1, 'white'],           // brown shingle, hip; carport
  [-14775, 9705, CR, 1.5, 'white'],         // brown shingle, clipped gable; porch; lattice mast
  [-14772, 9749, TP, 1, 'white'],           // dark grey metal
  [-14862, 9525, GN, 1.5, 'yellow'],        // metal; shed and garage of the same green
  [-14863, 9548, RB, 1.5, 'white'],         // brown shingle; porch
  [-14846, 9562, OR, 2, 'white'],           // blue-black metal mansard; long
  [-14850, 9579, Y, 1.5, 'white'],          // brown metal; closed porch; bargeboard
  [-14801, 9839, BT, 1, 'white'],           // grey shingle, hip
  [-14797, 9866, OR, 1, 'white'],           // navy metal, hip; garage south
  [-14723, 10013, W, 1.5, 'brown'],         // dark brown shingle; lean-to in front, three windows
  [-14705, 10078, RB, 1, 'brown'],          // grey shingle; long, for two; gravel yard south
  [-14694, 10130, OR, 1, 'white'],          // brown shingle; white gable
  [-14685, 10170, CR, 2, 'white'],          // dark metal; large garage door in the gable: a shop
  [-14685, 10191, CR, 1.5, 'brown'],        // dark metal, hip; glazed porch; dormer, brick chimney, garage north
  [-14736, 10144, CR, 1.5, 'white'],        // brown shingle; veranda; pale stone or painted brick
  [-14727, 10179, TP, 1.5, 'white'],        // brown metal; white porch; pointed dormer, brick chimney, lattice mast
  [-14726, 10208, OR, 2, 'white'],          // brown shingle; dark grey siding above, two white garage doors
  [-14712, 10246, CR, 1.5, 'white'],        // brown shingle; porch; red-brown gable
  [-14675, 10239, Y, 1.5, 'white'],         // brown shingle; closed lean-to in front; pointed dormer
  [-14654, 10333, W, 2, 'white'],           // grey shingle; low lean-to in front
  [-14698, 10457, GB, 1, 'white'],          // brown shingle; far back under maples and spruces
  [-14672, 10559, OR, 1, 'white'],          // brown shingle; striped awning, white garage south
  [-14667, 10583, LG, 1, 'white'],          // grey shingle; long garage
  [-14597, 10557, GB, 1, 'white'],          // grey shingle
  [-14927, 9361, Y, 1.5, 'white'],          // dark brown shingle; porch with a bare tin roof; pointed dormer
  [-14981, 9415, RB, 1, 'white'],           // brown shingle; behind a spruce
  [-15044, 9384, W, 1.5, 'brown'],          // taupe metal; three triple windows
  [-15099, 9398, W, 2, 'white'],            // dark shingle; grey shingles in the gable
  [-15121, 9404, LB, 1.5, 'white'],         // blue-grey metal; porch; dormer, blue shutters, long wing at the back
  [-15140, 9403, W, 2, 'white'],            // red metal
  [-15163, 9405, CR, 1.5, 'white'],         // grey metal; lean-to in front, three windows
  [-15190, 9427, LB, 1.5, 'white'],         // grey-white metal; porch
  [-15214, 9429, RB, 1.5, 'white'],         // dark grey shingle; three dormers
  [-15246, 9424, W, 1.5, 'dark'],           // dark shingle; glazed porch, black trim; garage west
  [-15282, 9441, Y, 1.5, 'white'],          // dark brown shingle; white porch; pointed dormer, two chimneys
  [-15326, 9446, RB, 1, 'white'],           // brown shingle
  [-15050, 9340, W, 1, 'white'],            // grey shingle, hip; pale stone, grey garage west
  [-15075, 9347, GB, 1, 'white'],           // brown-grey shingle; long, block and brick
  [-15099, 9353, W, 1, 'white'],            // dark shingle; carport
  [-15119, 9357, W, 1.5, 'white'],          // brown shingle; pointed dormer, buff chimney
  [-15140, 9360, W, 2, 'white'],            // brown shingle, hip; glazed porch in brown brick
  [-15161, 9366, OR, 1, 'white'],           // grey shingle; garage
  [-15195, 9372, TP, 1, 'white'],           // dark shingle; long
  [-15228, 9368, BG, 1, 'white'],           // grey shingle
  [-15256, 9383, OR, 1, 'white'],           // grey shingle; white gable, garage east
  [-15284, 9387, W, 1, 'white'],            // dark brown shingle; split level, white over brick
  [-14918, 9453, GB, 1, 'white'],           // grey shingle; Community Drive, brick
  [-14788, 9404, LG, 1.5, 'white'],         // grey shingle; gabled porch over the garage; Convent Street, north side
  // Neustadt and Ayton (street pictures, summer 2024)
  [2032.4, 8254.3, RB, 2, 'white'],         // hipped roof, wide eaves
  [2101.8, 8463.5, OR, 2, 'white'],         // large, on the corner of William Street
  [2080.3, 8156.2, CR, 2, 'white'],         // brown roof, a porch over the whole front
  [8162.7, 11007.3, LG, 2, 'white'],        // pointed gable, porch on wooden posts
  [8166.6, 11030.3, Y, 2, 'white'],         // gable to the street, porch
];
const G = new Map(), key = (x, z) => Math.floor(x / 64) * 65536 + Math.floor(z / 64); for (const l of L) { const k = key(l[0], l[1]); G.has(k) ? G.get(k).push(l) : G.set(k, [l]); }
export function look(b) { let r = null, d = 25; for (const w of b.W) for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const l of G.get(key(w.x + i * 8, w.z + j * 8)) || []) { const q = (l[0] - w.x) ** 2 + (l[1] - w.z) ** 2; if (q < d) { d = q; r = l; } } return r && { wall: K[r[2][0]], wc: r[2][1], n: r[3], trim: TRIM[r[4]] }; }
