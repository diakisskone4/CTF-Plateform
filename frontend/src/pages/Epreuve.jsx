import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { envoyer, useDonnees } from '../api.js'
import { useCTF } from '../contexte.js'
import Drapeau from '../Drapeau.jsx'
import Echec from './Echec.jsx'

export default function Epreuve() {
  const { slug } = useParams()
  const aller = useNavigate()
  const { annoncer, session } = useCTF()
  const { donnees: e, erreur, recharger } = useDonnees(`/epreuves/${encodeURIComponent(slug)}`)
  const [flag, setFlag] = useState('')
  const [enCours, setEnCours] = useState(false)

  if (!e) return <Echec erreur={erreur} />
  const fichier = e.fichier && `/api/epreuves/${e.slug}/fichier`
  const etat = session.etat // toujours à jour, même si le chrono vient de finir

  async function valider(evenement) {
    evenement.preventDefault()
    setEnCours(true)
    try {
      const { message } = await envoyer(`/epreuves/${e.slug}`, { flag })
      annoncer('succes', message, { page: '/', hisse: e.slug })
      aller('/')
    } catch (err) {
      annoncer('erreur', err.message)
      setEnCours(false)
      recharger() // le CTF a pu se terminer entre-temps
    }
  }

  return <>
    <div className="tete">
      <Drapeau motif={e.motif} aTrouver={!e.trouve} />
      <div><h1>{e.titre}</h1><p>{e.categorie}, {e.points} points</p></div>
    </div>
    <p>{e.description}</p>
    {etat === 'attente' && e.url && <p className="avis">
      Le serveur d'épreuves est fermé tant que le CTF est en attente.
      Ouvrez le CTF depuis l'administration pour essayer cette épreuve.
    </p>}
    {e.slug === 'bienvenue' && <p><Link className="bouton second" to="/regles">Ouvrir les règles</Link></p>}
    {e.texte && <pre className="donnees">{e.texte}</pre>}
    {fichier && e.fichier.endsWith('.png') && <img className="donnees" src={fichier} alt="Image de l'épreuve" />}
    {fichier && <p><a className="bouton second" href={fichier} download>Télécharger {e.fichier}</a></p>}
    {e.url && <p><a className="bouton second" href={e.url} target="_blank" rel="noopener noreferrer">Ouvrir l'épreuve</a></p>}
    {e.trouve && <p className="avis succes">Vous avez trouvé ce flag.</p>}
    {!e.trouve && etat === 'termine' &&
      <p className="avis">Le CTF est terminé : les flags ne sont plus acceptés.</p>}
    {!e.trouve && etat !== 'termine' && (
      <form className="formulaire" onSubmit={valider}>
        <label>Flag
          <input value={flag} onChange={(ev) => setFlag(ev.target.value)} required maxLength="200"
            placeholder="CTF{...}" autoComplete="off" spellCheck="false" />
        </label>
        <button disabled={enCours}>Envoyer le flag</button>
      </form>
    )}
    <p><Link to="/">Toutes les épreuves</Link></p>
  </>
}
