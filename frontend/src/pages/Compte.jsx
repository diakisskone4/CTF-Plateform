import { useState } from 'react'
import { Link } from 'react-router'
import { envoyer } from '../api.js'
import { useCTF } from '../contexte.js'

export default function Compte({ nouveau = false }) {
  const { setSession } = useCTF()
  const [erreur, setErreur] = useState(null)
  const [enCours, setEnCours] = useState(false)
  const action = nouveau ? 'Créer un compte' : 'Se connecter'

  async function valider(evenement) {
    evenement.preventDefault()
    const champs = Object.fromEntries(new FormData(evenement.currentTarget))
    setEnCours(true)
    setErreur(null)
    try {
      setSession(await envoyer(nouveau ? '/inscription' : '/connexion', champs))
    } catch (e) {
      setErreur(e.message)
      setEnCours(false)
    }
  }

  return <>
    <h1>{action}</h1>
    {erreur && <p className="avis erreur" role="alert">{erreur}</p>}
    <form className="formulaire" onSubmit={valider}>
      <label>Pseudo<input name="pseudo" required maxLength="20" autoComplete="username" /></label>
      <label>Mot de passe{nouveau && ' (8 caractères minimum)'}
        <input name="mdp" type="password" required maxLength="200"
          autoComplete={nouveau ? 'new-password' : 'current-password'} />
      </label>
      {nouveau && <label>Code d'inscription, donné par votre professeur
        <input name="code" required autoComplete="off" />
      </label>}
      <button disabled={enCours}>{action}</button>
    </form>
    {nouveau
      ? <p>Déjà inscrit ? <Link to="/connexion">Se connecter</Link></p>
      : <p>Pas encore de compte ? <Link to="/inscription">Créer un compte</Link></p>}
  </>
}
