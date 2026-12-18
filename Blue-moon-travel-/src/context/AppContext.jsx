import { createContext, useContext, useEffect, useState } from 'react';

const AppContext = createContext(null);

function readSavedDestinations() {
  try {
    const stored = JSON.parse(localStorage.getItem('bluemoon:saved') || '[]');
    return Array.isArray(stored) ? stored : [];
  } catch (error) {
    console.error('Unable to read saved trips from local storage.', error);
    return [];
  }
}

export function AppProvider({ children }) {
  const [savedIds, setSavedIds] = useState(readSavedDestinations);

  useEffect(() => {
    try {
      localStorage.setItem('bluemoon:saved', JSON.stringify(savedIds));
    } catch (error) {
      console.error('Unable to save trips to local storage.', error);
    }
  }, [savedIds]);

  const toggleSaved = (id) => {
    setSavedIds((current) =>
      current.includes(id) ? current.filter((savedId) => savedId !== id) : [...current, id]
    );
  };

  return (
    <AppContext.Provider value={{ savedIds, toggleSaved }}>
      {children}
    </AppContext.Provider>
  );
}

export function useSavedDestinations() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useSavedDestinations must be used within AppProvider.');
  }
  return context;
}
