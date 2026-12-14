import { useDonnees } from '../api.js'
import Echec from './Echec.jsx'

export default function Regles() {
  const { donnees, erreur } = useDonnees('/regles')
  return <>
    <h1>Règles</h1>
    <ul>
      <li>Un flag ressemble à <code>{'CTF{texte_1a2b3c4d}'}</code>. Envoyez-le en entier, accolades comprises.</li>
      <li>Chaque flag rapporte ses points une seule fois par joueur.</li>
      <li>Le jeu est individuel : ne partagez ni flag ni solution.</li>
      <li>Après 10 réponses fausses en une minute, vous devez patienter.</li>
      <li>Attaquez uniquement le serveur d'épreuves (port 8001). La plateforme (port 8000), le VPN et les ordinateurs des autres joueurs sont interdits.</li>
      <li>Ne surchargez pas le serveur : pas de déni de service ni de scan massif. Aucune épreuve n'en a besoin.</li>
      <li>N'utilisez ces techniques que sur des systèmes pour lesquels vous avez une autorisation. Ailleurs, c'est illégal.</li>
    </ul>
    <Echec erreur={erreur} />
    {donnees?.flag && <p>Vous avez tout lu, voici votre premier flag : <code>{donnees.flag}</code></p>}
  </>
}
