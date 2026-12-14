import { useEffect } from 'react'
import { Link } from 'react-router'
import { useDonnees } from '../api.js'
import { useCTF } from '../contexte.js'
import { GrandChrono } from '../Chrono.jsx'
import Drapeau from '../Drapeau.jsx'
import Echec from './Echec.jsx'

function Carte({ epreuve: e }) {
  let statut = "Personne ne l'a trouvé"
  if (e.trouve) statut = 'Trouvé'
  else if (e.nombre === 1) statut = "1 joueur l'a trouvé"
  else if (e.nombre > 1) statut = `${e.nombre} joueurs l'ont trouvé`
  return (
    <li>
      <Link className={e.trouve ? 'carte trouvee' : 'carte'} to={`/epreuves/${e.slug}`}>
        <Drapeau motif={e.motif} aTrouver={!e.trouve} />
        <strong>{e.titre}</strong>
        <span className="points">{e.points} pts</span>
        <span className="nb">{statut}</span>
      </Link>
    </li>
  )
}

export default function Epreuves() {
  const { session, avis } = useCTF()
  // Rafraîchi régulièrement : les épreuves apparaissent dès l'ouverture du CTF.
  const { donnees: d, erreur, recharger } = useDonnees('/epreuves', 10)
  useEffect(() => { recharger() }, [session.etat, recharger])
  if (!d) return <Echec erreur={erreur} />

  return <>
    <Echec erreur={erreur} />
    <GrandChrono />
    <h1><span className="invite">root@ctf:~$</span> {session.joueur.pseudo}</h1>
    <p className="score">
      {d.points} points sur {session.total}
      {d.rang && d.points > 0 && `, ${d.rang}${d.rang === 1 ? 'er' : 'e'} sur ${d.joueurs}`}
    </p>
    <ul className="drisse" aria-label="Flags trouvés">
      {d.trouves.map((e) => (
        <li key={e.slug} title={e.titre} className={avis?.hisse === e.slug ? 'hisse' : undefined}>
          <Drapeau motif={e.motif} />
        </li>
      ))}
      {d.trouves.length === 0 &&
        <li className="vide">Vos flags seront hissés ici. Commencez par « Bienvenue à bord ».</li>}
    </ul>
    {d.etat === 'attente' && <p className="avis">
      {session.joueur.admin
        ? "Les joueurs ne voient pas encore les épreuves. Ouvrez le CTF depuis l'administration."
        : "Le CTF n'a pas encore commencé. Les épreuves apparaîtront ici au départ."}
    </p>}
    {d.groupes.map((g) => (
      <section key={g.categorie}>
        <h2>{g.categorie}</h2>
        <ul className="cartes">{g.epreuves.map((e) => <Carte key={e.slug} epreuve={e} />)}</ul>
      </section>
    ))}
  </>
}
