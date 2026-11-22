// Capture, au démarrage, ce qui exige le contexte Nuxt (toasts, configuration) : les appels à l'API
// se poursuivent après un `await`, où `useToast()` et `useRuntimeConfig()` ne sont plus utilisables.
import { definirContexte } from '~/composables/useApi'

export default defineNuxtPlugin(() => {
  definirContexte(useToast(), useRuntimeConfig().public.apiBase as string)
})
