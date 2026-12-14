import { useId } from 'react'

// Drapeaux du code international des signaux maritimes (30 x 24).
const B = '#0b4ea2', J = '#ffcd00', R = '#d3222a', W = '#ffffff', N = '#101b33'

const r = (x, y, l, h, c) => <rect key={`${x} ${y} ${l}`} x={x} y={y} width={l} height={h} fill={c} />
const fond = (c) => <rect key="fond" width="30" height="24" fill={c} />
const trait = (d, c) => <path key={d} d={d} stroke={c} strokeWidth="5" fill="none" />

const damier = [0, 1, 2, 3].flatMap((x) =>
  [0, 1, 2, 3].filter((y) => (x + y) % 2 === 0).map((y) => r(x * 7.5, y * 6, 7.5, 6, B)))

const MOTIFS = {
  C: [fond(B), r(0, 4.8, 30, 14.4, W), r(0, 9.6, 30, 4.8, R)],
  D: [fond(J), r(0, 6, 30, 12, B)],
  E: [fond(B), r(0, 12, 30, 12, R)],
  F: [fond(W), <path key="losange" d="M15 0 30 12 15 24 0 12z" fill={R} />],
  H: [fond(W), r(15, 0, 15, 24, R)],
  J: [fond(B), r(0, 8, 30, 8, W)],
  K: [fond(J), r(15, 0, 15, 24, B)],
  L: [fond(J), r(15, 0, 15, 12, N), r(0, 12, 15, 12, N)],
  N: [fond(W), ...damier],
  P: [fond(B), r(10, 8, 10, 8, W)],
  R: [fond(R), trait('M15 0V24M0 12H30', J)],
  S: [fond(W), r(9, 7, 12, 10, B)],
  T: [fond(R), r(10, 0, 10, 24, W), r(20, 0, 10, 24, B)],
  U: [fond(R), r(15, 0, 15, 12, W), r(0, 12, 15, 12, W)],
  V: [fond(W), trait('M0 0 30 24M30 0 0 24', R)],
  W: [fond(B), r(5, 4, 20, 16, W), r(10, 8, 10, 8, R)],
  // A et B : guidon à deux pointes
  A: [fond(W), <path key="a" d="M15 0H30L22 12 30 24H15z" fill={B} />],
  B: [<path key="b" d="M0 0H30L22 12 30 24H0z" fill={R} />],
  G: [fond(J), r(5, 0, 5, 24, B), r(15, 0, 5, 24, B), r(25, 0, 5, 24, B)],
  I: [fond(J), <circle key="i" cx="15" cy="12" r="6" fill={N} />],
  M: [fond(B), trait('M0 0 30 24M30 0 0 24', W)],
  O: [fond(J), <path key="o" d="M0 0H30V24z" fill={R} />],
  Q: [fond(J)],
  X: [fond(W), trait('M15 0V24M0 12H30', B)],
  Y: [fond(J), ...[-24, -12, 0, 12, 24].map((d) => (
    <path key={d} d={`M${d} 24 ${d + 24} 0`} stroke={R} strokeWidth="4.2" fill="none" />))],
  Z: [<path key="z1" d="M0 0H30L15 12z" fill={J} />, <path key="z2" d="M30 0V24L15 12z" fill={B} />,
    <path key="z3" d="M30 24H0L15 12z" fill={R} />, <path key="z4" d="M0 24V0L15 12z" fill={N} />],
}

// Flammes numériques 0 à 9 : triangles.
const FLAMMES = {
  0: [fond(J), r(9, 0, 9, 24, R)],
  1: [fond(W), <circle key="c" cx="10" cy="12" r="4.5" fill={R} />],
  2: [fond(B), <circle key="c" cx="10" cy="12" r="4.5" fill={W} />],
  3: [fond(R), r(9, 0, 9, 24, W), r(18, 0, 12, 24, B)],
  4: [fond(R), trait('M10 0V24M0 12H30', W)],
  5: [fond(J), r(13, 0, 17, 24, B)],
  6: [fond(N), r(0, 12, 30, 12, W)],
  7: [fond(J), r(0, 12, 30, 12, R)],
  8: [fond(W), trait('M10 0V24M0 12H30', R)],
  9: [fond(W), r(0, 0, 13, 12, N), r(13, 12, 17, 12, N), r(0, 12, 13, 12, R)],
}

export default function Drapeau({ motif, aTrouver = false }) {
  const id = `flamme-${useId().replace(/[^\w-]/g, '')}` // utilisable dans url(#...)
  const flamme = FLAMMES[motif]
  const classe = `drapeau${flamme ? ' flamme' : ''}${aTrouver ? ' a-trouver' : ''}`
  return (
    <svg className={classe} viewBox="0 0 30 24" aria-hidden="true">
      {flamme ? <>
        <clipPath id={id}><path d="M0 0 30 12 0 24z" /></clipPath>
        <g clipPath={`url(#${id})`}>{flamme}</g>
      </> : MOTIFS[motif] ?? fond(N)}
    </svg>
  )
}
