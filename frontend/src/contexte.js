import { createContext, useContext } from 'react'

/** { session, setSession, rafraichirSession, avis, annoncer } */
export const Contexte = createContext(null)
export const useCTF = () => useContext(Contexte)
