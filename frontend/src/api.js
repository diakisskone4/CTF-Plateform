import { useCallback, useEffect, useState } from 'react'

let csrf = ''

async function appeler(chemin, options) {
  let reponse
  try {
    reponse = await fetch(`/api${chemin}`, options)
  } catch {
    throw new Error('Le serveur ne répond pas. Vérifiez que votre VPN est activé.')
  }
  const donnees = await reponse.json().catch(() => ({}))
  if (!reponse.ok) {
    const erreur = new Error(donnees.erreur || 'Erreur du serveur. Réessayez.')
    erreur.code = reponse.status
    erreur.csrf = donnees.csrf
    throw erreur
  }
  if (donnees.csrf) csrf = donnees.csrf
  return donnees
}

export const lire = (chemin) => appeler(chemin)

export async function envoyer(chemin, corps = {}) {
  const essai = () =>
    appeler(chemin, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
      body: JSON.stringify(corps),
    })
  try {
    return await essai()
  } catch (erreur) {
    if (!erreur.csrf) throw erreur
    await lire('/session') // jeton périmé : on en prend un nouveau, puis on réessaie
    return essai()
  }
}

/** Charge des données, puis les rafraîchit toutes les `secondes` si demandé. */
export function useDonnees(chemin, secondes = 0) {
  const [resultat, setResultat] = useState({ chemin })

  const recharger = useCallback(
    () =>
      lire(chemin).then(
        (donnees) => setResultat({ chemin, donnees }),
        (erreur) =>
          // Une coupure passagère ne doit pas effacer ce qui est déjà affiché.
          setResultat((avant) => ({
            chemin,
            donnees: avant.chemin === chemin && !erreur.code ? avant.donnees : undefined,
            erreur,
          })),
      ),
    [chemin],
  )

  useEffect(() => {
    recharger()
    if (!secondes) return
    const minuterie = setInterval(recharger, secondes * 1000)
    return () => clearInterval(minuterie)
  }, [recharger, secondes])

  // Ne jamais montrer les données de la page précédente.
  const actuel = resultat.chemin === chemin ? resultat : {}
  return { donnees: actuel.donnees, erreur: actuel.erreur, recharger }
}
