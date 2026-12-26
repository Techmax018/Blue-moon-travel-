import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL?.trim()
const supabaseKey = (
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
  || import.meta.env.VITE_SUPABASE_ANON_KEY
)?.trim()

export const supabase = supabaseUrl && supabaseKey
  ? createClient(supabaseUrl, supabaseKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
      },
    })
  : null

export function requireSupabase() {
  if (!supabase) {
    throw new Error(
      'Supabase authentication is not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY.',
    )
  }
  return supabase
}

export async function persistAuthSession(session) {
  if (!session?.access_token || !session?.refresh_token) {
    throw new Error('Supabase did not return a complete sign-in session.')
  }

  const { error } = await requireSupabase().auth.setSession({
    access_token: session.access_token,
    refresh_token: session.refresh_token,
  })
  if (error) {
    throw new Error('Unable to save your sign-in session. Please sign in again.')
  }

  localStorage.removeItem('authToken')
}

export async function getAccessToken() {
  if (!supabase) return localStorage.getItem('authToken')

  const { data, error } = await supabase.auth.getSession()
  if (error) {
    throw new Error('Unable to restore your sign-in session. Please sign in again.')
  }
  return data.session?.access_token || null
}
