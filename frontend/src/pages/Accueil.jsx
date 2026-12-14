import { Link } from 'react-router'
import { useCTF } from '../contexte.js'
import hacker from '../img/hacker.svg'

export default function Accueil() {
  const { session } = useCTF()
  return (
    <main className="une">
      <div className="large une-grille">
        <div>
          <p className="terminal">root@ctf:~$ ./lancer --mode capture-the-flag</p>
          <h1>Trouvez les flags <span className="vert">avant les autres</span><span className="curseur" aria-hidden="true" /></h1>
          <p>Chaque épreuve cache un flag. Trouvez-le, envoyez-le, gagnez des points.
            Cryptographie, web, investigation, réseau, rétro-ingénierie : {session.total} points à prendre.</p>
          <p className="actions">
            <Link className="bouton" to="/inscription">Créer un compte</Link>
            <Link className="bouton second" to="/connexion">Se connecter</Link>
          </p>
        </div>
        <img className="illustration" src={hacker} alt="" />
      </div>
    </main>
  )
}
