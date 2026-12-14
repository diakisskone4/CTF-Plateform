import { useDonnees } from '../api.js'
import { useCTF } from '../contexte.js'
import Drapeau from '../Drapeau.jsx'
import Echec from './Echec.jsx'

export default function Classement() {
  const { session } = useCTF()
  const { donnees, erreur } = useDonnees('/classement', 10)
  return <>
    <h1>Classement</h1>
    <Echec erreur={erreur} />
    {donnees?.rangs.length === 0 && <p>Aucun joueur inscrit pour le moment.</p>}
    {donnees?.rangs.length > 0 && <>
      <div className="defile"><table>
        <thead><tr><th className="n">Rang</th><th>Joueur</th><th className="n">Points</th><th>Flags trouvés</th></tr></thead>
        <tbody>{donnees.rangs.map((j) => (
          <tr key={j.pseudo} className={j.pseudo === session.joueur?.pseudo ? 'moi' : undefined}>
            <td className="n">{j.rang}</td><td>{j.pseudo}</td><td className="n">{j.points}</td>
            <td aria-label={`${j.motifs.length} flags`}>{j.motifs.map((m) => <Drapeau key={m} motif={m} />)}</td>
          </tr>
        ))}</tbody>
      </table></div>
      <p>Mise à jour toutes les 10 secondes. À égalité de points, le premier arrivé passe devant.</p>
    </>}
  </>
}
