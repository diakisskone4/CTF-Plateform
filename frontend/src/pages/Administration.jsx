import { envoyer, useDonnees } from '../api.js'
import { useState } from 'react'
import { formaterDuree, useMaintenant } from '../Chrono.jsx'
import { useCTF } from '../contexte.js'
import Echec from './Echec.jsx'

const ETATS = { attente: 'en attente, épreuves cachées', ouvert: 'ouvert', termine: 'terminé' }
const DUREES = [[30, '30 min'], [60, '1 h'], [90, '1 h 30'], [120, '2 h'], [180, '3 h']]
const ACTIONS = [['ouvert', 'Ouvrir le CTF'], ['termine', 'Terminer le CTF'], ['attente', 'Remettre en attente']]

export default function Administration() {
  const { annoncer, session, rafraichirSession } = useCTF()
  const maintenant = useMaintenant()
  const [heure, setHeure] = useState('')
  const [heures, setHeures] = useState('1')
  const [minutes, setMinutes] = useState('0')
  const { donnees: d, erreur, recharger } = useDonnees('/admin', 10)
  if (!d) return <Echec erreur={erreur} />
  const ouvert = d.etat === 'ouvert'

  // Hors de l'état « ouvert », lancer le chrono ouvre aussi le CTF.
  const programmer = (fin) => agir('/chrono', ouvert ? { fin } : { fin, ouvrir: true })
  const lancer = (duree) => programmer(maintenant + duree * 60000)

  function lancerDureeLibre(evenement) {
    evenement.preventDefault()
    const total = (Number(heures) || 0) * 60 + (Number(minutes) || 0)
    if (total <= 0) return annoncer('erreur', 'Indiquez une durée d’au moins une minute.')
    lancer(total)
  }

  async function agir(chemin, corps) {
    try {
      annoncer('succes', (await envoyer(`/admin${chemin}`, corps)).message)
    } catch (e) {
      annoncer('erreur', e.message)
    }
    window.scrollTo(0, 0)
    recharger()
    rafraichirSession()
  }

  const confirmer = (question, chemin) => { if (window.confirm(question)) agir(chemin) }

  function programmerHeure(evenement) {
    evenement.preventDefault()
    programmer(new Date(heure).getTime())
  }

  return <>
    <Echec erreur={erreur} />
    <h1>Administration</h1>
    <p>État du CTF : <strong>{ETATS[d.etat]}</strong></p>
    <div className="etats">
      {ACTIONS.filter(([etat]) => etat !== d.etat).map(([etat, texte], i) => (
        <button key={etat} className={i ? 'second' : undefined} onClick={() => agir('/etat', { etat })}>{texte}</button>
      ))}
    </div>
    <p>Code d'inscription à donner aux étudiants : <code>{d.code}</code></p>

    <h2>Chrono</h2>
    {session.fin ? <p>
      Le CTF s'arrêtera tout seul à <strong>{new Date(session.fin).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}</strong>
      {' '}le {new Date(session.fin).toLocaleDateString('fr-FR')}, dans <strong>{formaterDuree(session.fin - maintenant)}</strong>.
      Les joueurs voient le compte à rebours en haut de leur écran.
    </p> : <p>
      Aucun chrono : le CTF s'arrêtera seulement quand vous cliquerez sur « Terminer le CTF ».
    </p>}
    <div className="panneau-chrono">
      <p>{ouvert ? 'Durée du CTF à partir de maintenant :' : 'Ouvrir le CTF maintenant, pour une durée de :'}</p>
      <div className="etats">
        {DUREES.map(([duree, texte]) => (
          <button key={duree} className="second" onClick={() => lancer(duree)}>{texte}</button>
        ))}
      </div>
      <form className="duree-libre" onSubmit={lancerDureeLibre}>
        <label>Heures<input type="number" min="0" max="167" value={heures}
          onChange={(e) => setHeures(e.target.value)} /></label>
        <label>Minutes<input type="number" min="0" max="59" value={minutes}
          onChange={(e) => setMinutes(e.target.value)} /></label>
        <button>{ouvert ? 'Lancer le chrono' : 'Ouvrir le CTF et lancer le chrono'}</button>
      </form>
      <form className="formulaire chrono-heure" onSubmit={programmerHeure}>
        <label>Ou arrêter à une heure précise
          <input type="datetime-local" required value={heure} onChange={(e) => setHeure(e.target.value)} />
        </label>
        <button className="second">{ouvert ? "Programmer l'arrêt" : "Ouvrir et programmer l'arrêt"}</button>
      </form>
      {session.fin && <p><button className="danger" onClick={() => agir('/chrono', { fin: null })}>Retirer le chrono</button></p>}
      <p className="note">Les joueurs voient le compte à rebours en haut de leur écran. À zéro, le CTF se termine tout seul et les flags ne sont plus acceptés.</p>
    </div>

    <h2>Joueurs</h2>
    <p><a href="/api/admin/resultats.csv" download>Télécharger les résultats (CSV)</a></p>
    <div className="defile"><table>
      <thead><tr><th className="n">Rang</th><th>Joueur</th><th className="n">Points</th><th className="n">Flags</th><th>Compte</th></tr></thead>
      <tbody>
        {d.joueurs.map((j) => (
          <tr key={j.id}>
            <td className="n">{j.rang}</td><td>{j.pseudo}</td><td className="n">{j.points}</td><td className="n">{j.flags}</td>
            <td>
              <button className="second" onClick={() => agir(`/joueurs/${j.id}/mdp`)}>Nouveau mot de passe</button>
              <button className="danger" onClick={() => confirmer(
                `Supprimer définitivement ${j.pseudo}, ses points et ses envois ?`, `/joueurs/${j.id}/supprimer`)}>
                Supprimer
              </button>
            </td>
          </tr>
        ))}
        {d.joueurs.length === 0 && <tr><td colSpan="5">Aucun joueur inscrit. Donnez le code d'inscription à vos étudiants.</td></tr>}
      </tbody>
    </table></div>
    {d.joueurs.length > 1 && <p className="tout-supprimer">
      <button className="danger" onClick={() => confirmer(
        `Supprimer définitivement les ${d.joueurs.length} joueurs, leurs points et leurs envois ? Votre compte professeur est conservé.`,
        '/joueurs/supprimer-tous')}>Supprimer tous les joueurs</button>
    </p>}

    <h2>Derniers envois</h2>
    <div className="defile"><table>
      <thead><tr><th>Heure (UTC)</th><th>Joueur</th><th>Épreuve</th><th>Réponse</th><th>Résultat</th></tr></thead>
      <tbody>
        {d.envois.map((e) => (
          <tr key={e.id}><td>{e.heure}</td><td>{e.pseudo}</td><td>{e.epreuve}</td>
            <td className="reponse"><code>{e.reponse}</code></td><td>{e.exact ? 'Exact' : 'Faux'}</td></tr>
        ))}
        {d.envois.length === 0 && <tr><td colSpan="5">Aucun flag envoyé.</td></tr>}
      </tbody>
    </table></div>
  </>
}
