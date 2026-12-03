import React, { createContext, useContext, useEffect, useState } from 'react';
import { client, setCsrf, api } from '../api/client';
import type { Identity, Settings } from '../api/types';
interface Context {
  identity: Identity;
  error: string;
  settings: Settings | null;
  selected: number;
  setSelected: (id: number) => void;
  reloadIdentity: () => Promise<void>;
}
const Workspace = createContext<Context | null>(null);
export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [identity, setIdentity] = useState<Identity>({
    authenticated: false,
    simulated: false,
    permissions: [],
    csrf_token: null,
  });
  const [settings, setSettings] = useState<Settings | null>(null);
  const [selected, setSelected] = useState(1);
  const [error, setError] = useState('');
  async function reloadIdentity() {
    setError('');
    try {
      const [user, config] = await Promise.all([client.identity(), client.settings()]);
      setIdentity(user);
      setCsrf(user.csrf_token);
      setSettings(config);
    } catch (error) {
      setError((error as Error).message);
      throw error;
    }
  }
  useEffect(() => {
    reloadIdentity().catch(() => {});
  }, []);
  return (
    <Workspace.Provider
      value={{ identity, settings, selected, setSelected, reloadIdentity, error }}
    >
      {children}
    </Workspace.Provider>
  );
}
export function useWorkspace() {
  const context = useContext(Workspace);
  if (!context) throw Error('Workspace provider missing');
  return context;
}
