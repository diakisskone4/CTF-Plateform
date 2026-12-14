import { useEffect } from 'react'
import { useCTF } from '../contexte.js'

/** Affiche l'erreur de chargement d'une page. Une session fermée renvoie à la connexion. */
export default function Echec({ erreur }) {
  const { rafraichirSession } = useCTF()
  const refuse = erreur?.code === 401 || erreur?.code === 404
  useEffect(() => { if (refuse) rafraichirSession() }, [refuse, rafraichirSession])
  return erreur ? <p className="avis erreur" role="alert">{erreur.message}</p> : null
}
