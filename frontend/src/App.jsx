import { useCallback, useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router'
import { envoyer, lire } from './api.js'
import Chrono from './Chrono.jsx'
import Fond from './Fond.jsx'
import { Contexte } from './contexte.js'
import Accueil from './pages/Accueil.jsx'
import Administration from './pages/Administration.jsx'
import Classement from './pages/Classement.jsx'
import Compte from './pages/Compte.jsx'
import Epreuve from './pages/Epreuve.jsx'
import Epreuves from './pages/Epreuves.jsx'
import Introuvable from './pages/Introuvable.jsx'
import Regles from './pages/Regles.jsx'

export default function App() {
  const [session, setSessionBrute] = useState(null)
  const [ecart, setEcart] = useState(0)
  const [panne, setPanne] = useState(null)
  const [avis, setAvis] = useState(null)
  const { pathname } = useLocation()
  const aller = useNavigate()

  // Écart entre l'horloge du serveur et celle de cet appareil, pour un chrono juste.
  const setSession = useCallback((s) => {
    setEcart(s.maintenant - Date.now())
    setSessionBrute(s)
  }, [])
  const rafraichirSession = useCallback(
    () => lire('/session').then((s) => { setSession(s); setPanne(null) }, setPanne), [setSession])
  useEffect(() => {
    rafraichirSession()
    // L'état du CTF (ouverture, fin, chrono) est relu régulièrement.
    const minuterie = setInterval(rafraichirSession, 10000)
    return () => clearInterval(minuterie)
  }, [rafraichirSession])

  // Un avis appartient à une page : il disparaît quand on la quitte.
  useEffect(() => {
    setAvis((a) => (a && a.page !== pathname ? null : a))
    window.scrollTo(0, 0)
  }, [pathname])
  const annoncer = (genre, texte, { page = pathname, hisse } = {}) => setAvis({ genre, texte, page, hisse })

  if (!session) {
    return (
      <main className="large">
        {panne && <>
          <p className="avis erreur" role="alert">{panne.message}</p>
          <button onClick={rafraichirSession}>Réessayer</button>
        </>}
      </main>
    )
  }

  const { joueur } = session
  const seDeconnecter = async () => {
    try {
      setSession(await envoyer('/deconnexion'))
      aller('/')
    } catch (e) {
      annoncer('erreur', e.message)
    }
  }
  const prive = (page) => (joueur ? page : <Navigate to="/connexion" replace />)
  const visiteur = (page) => (joueur ? <Navigate to="/" replace /> : page)

  return (
    <Contexte value={{ session, setSession, rafraichirSession, avis, annoncer, ecart }}>
      <title>{session.nom}</title>
      <Fond />
      <nav className="barre">
        <div className="large">
          <Link className="marque" to="/"><span aria-hidden="true">&gt;_</span> {session.nom}</Link>
          <Chrono />
          {joueur && <NavLink to="/" end>Épreuves</NavLink>}
          <NavLink to="/classement">Classement</NavLink>
          {joueur && <NavLink to="/regles">Règles</NavLink>}
          {joueur?.admin && <NavLink to="/admin">Administration</NavLink>}
          {joueur ? <button onClick={seDeconnecter}>Se déconnecter</button>
            : <NavLink to="/connexion">Se connecter</NavLink>}
        </div>
      </nav>
      {!joueur && pathname === '/' ? <Accueil /> : (
        <main className="large">
          {session.etat === 'termine' && joueur && !joueur.admin && pathname !== '/classement' && (
            <section className="arret" role="alert">
              <h2>CTF arrêté</h2>
              <p>Les flags ne sont plus acceptés. Veuillez vérifier le classement.</p>
              <Link className="bouton" to="/classement">Voir le classement</Link>
            </section>
          )}
          <div role="status">
            {avis?.page === pathname && <p className={`avis ${avis.genre}`}>{avis.texte}</p>}
          </div>
          <Routes>
            <Route path="/" element={<Epreuves />} />
            <Route path="/connexion" element={visiteur(<Compte key="connexion" />)} />
            <Route path="/inscription" element={visiteur(<Compte key="inscription" nouveau />)} />
            <Route path="/epreuves/:slug" element={prive(<Epreuve />)} />
            <Route path="/classement" element={<Classement />} />
            <Route path="/regles" element={prive(<Regles />)} />
            <Route path="/admin" element={joueur?.admin ? <Administration /> : <Introuvable />} />
            <Route path="*" element={<Introuvable />} />
          </Routes>
        </main>
      )}
    </Contexte>
  )
}
