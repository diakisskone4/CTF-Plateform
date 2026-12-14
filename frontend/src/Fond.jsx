import { useEffect, useRef } from 'react'

const SIGNES = '01{}<>/\\$#;:=+*CTF0123456789abcdef'

/** Pluie de code en arrière-plan. Immobile si l'utilisateur limite les animations. */
export default function Fond() {
  const toile = useRef(null)

  useEffect(() => {
    const canvas = toile.current
    const ctx = canvas.getContext('2d')
    const calme = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const taille = 16
    let colonnes = [], minuterie

    function redimensionner() {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
      colonnes = Array.from({ length: Math.ceil(canvas.width / taille) },
        () => Math.floor(Math.random() * -canvas.height / taille))
      ctx.fillStyle = '#05090b'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
    }

    function image() {
      ctx.fillStyle = 'rgba(5, 9, 11, 0.12)'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.font = `${taille - 2}px Consolas, monospace`
      colonnes.forEach((y, i) => {
        const signe = SIGNES[Math.floor(Math.random() * SIGNES.length)]
        ctx.fillStyle = Math.random() < 0.04 ? '#d7fff0' : '#00ff9c'
        ctx.fillText(signe, i * taille, y * taille)
        colonnes[i] = y * taille > canvas.height && Math.random() > 0.975 ? 0 : y + 1
      })
    }

    redimensionner()
    if (calme) {
      for (let i = 0; i < 60; i++) image()
    } else {
      minuterie = setInterval(() => { if (!document.hidden) image() }, 60)
    }
    window.addEventListener('resize', redimensionner)
    return () => {
      clearInterval(minuterie)
      window.removeEventListener('resize', redimensionner)
    }
  }, [])

  return <canvas ref={toile} className="fond-code" aria-hidden="true" />
}
