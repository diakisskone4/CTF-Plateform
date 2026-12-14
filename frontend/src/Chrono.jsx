import { useEffect, useState } from 'react'
import { useCTF } from './contexte.js'

export function formaterDuree(ms) {
  const s = Math.max(0, Math.ceil(ms / 1000))
  const h = Math.floor(s / 3600)
  const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  return h ? `${h}:${mm}:${ss}` : `${mm}:${ss}`
}

/** Heure du serveur, mise à jour chaque seconde. */
export function useMaintenant() {
  const { ecart } = useCTF()
  const [maintenant, setMaintenant] = useState(() => Date.now() + ecart)
  useEffect(() => {
    setMaintenant(Date.now() + ecart)
    const minuterie = setInterval(() => setMaintenant(Date.now() + ecart), 1000)
    return () => clearInterval(minuterie)
  }, [ecart])
  return maintenant
}

/** Compte à rebours affiché dans la barre, pour tout le monde. */
export default function Chrono() {
  const { session, rafraichirSession } = useCTF()
  const maintenant = useMaintenant()
  const actif = Boolean(session.fin) && session.etat !== 'termine'
  const restant = actif ? session.fin - maintenant : 0

  // À zéro, on redemande l'état au serveur (toutes les 2 s) jusqu'à ce qu'il annonce la fin.
  const tranche = actif && restant <= 0 ? Math.floor(maintenant / 2000) : null
  useEffect(() => { if (tranche !== null) rafraichirSession() }, [tranche, rafraichirSession])

  if (!actif) return null
  return (
    <span className={restant < 5 * 60000 ? 'chrono urgent' : 'chrono'} role="timer">
      Fin dans {formaterDuree(restant)}
    </span>
  )
}

/** Grand compte à rebours, en haut de la page des épreuves. */
export function GrandChrono() {
  const { session } = useCTF()
  const maintenant = useMaintenant()
  if (!session.fin || session.etat === 'termine') return null
  const restant = Math.max(0, session.fin - maintenant)
  const duree = session.debut ? session.fin - session.debut : 0
  const part = duree > 0 ? Math.min(1, restant / duree) : 1
  const urgent = restant < 5 * 60000
  const heure = new Date(session.fin).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
  return (
    <section className={urgent ? 'grand-chrono urgent' : 'grand-chrono'} aria-label="Temps restant">
      <div>
        <p className="etiquette">{session.etat === 'attente' ? 'Chrono lancé, départ imminent' : 'Temps restant'}</p>
        <p className="temps">{formaterDuree(restant)}</p>
      </div>
      <p className="fin-prevue">Fin du CTF à <strong>{heure}</strong></p>
      <div className="jauge" aria-hidden="true"><span style={{ width: `${part * 100}%` }} /></div>
    </section>
  )
}
