import { reactive } from 'vue'
import { supabase } from './supabase'

export const auth = reactive({
  session: null,
  user: null,
  authorized: false,
  loading: true,
  error: '',
})

let authPromise

async function applySession(session) {
  auth.session = session
  auth.user = session?.user || null
  auth.authorized = false
  auth.error = ''
  if (!auth.user) {
    auth.loading = false
    return
  }

  const email = auth.user.email?.toLowerCase()
  const { data, error } = await supabase
    .from('authorized_editors')
    .select('email')
    .eq('email', email)
    .maybeSingle()

  if (error) {
    auth.error = 'No se pudo validar el acceso autorizado.'
    auth.loading = false
    return
  }
  auth.authorized = Boolean(data)
  auth.loading = false
}

export function initAuth() {
  if (authPromise) return authPromise
  authPromise = (async () => {
    const { data, error } = await supabase.auth.getSession()
    if (error) {
      auth.error = 'No se pudo iniciar la sesión.'
      auth.loading = false
      return
    }
    await applySession(data.session)
    supabase.auth.onAuthStateChange((_event, session) => {
      auth.loading = true
      applySession(session)
    })
  })()
  return authPromise
}

export async function signInWithGoogle() {
  auth.error = ''
  const { error } = await supabase.auth.signInWithOAuth({
    provider: 'google',
    options: {
      redirectTo: `${window.location.origin}/login`,
      queryParams: { prompt: 'select_account' },
    },
  })
  if (error) auth.error = error.message
}

export async function signOut() {
  auth.error = ''
  const { error } = await supabase.auth.signOut()
  if (error) auth.error = error.message
  await applySession(null)
}
