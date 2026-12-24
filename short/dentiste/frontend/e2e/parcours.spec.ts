// Parcours complet : prospect → messages LinkedIn → client → configurateur → commande → devis →
// payée → production et livraison (le worker est lancé une fois, comme le ferait le conteneur).
import { execSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const ici = fileURLToPath(new URL('.', import.meta.url))
const worker = () => execSync('uv run prospection worker --une-fois --sans-archive', {
  cwd: `${ici}../..`, env: { ...process.env, PROSPECTION_DATA_DIR: `${ici}../.e2e-data` }, stdio: 'ignore'
})

test('prospect, messages, commande, devis, livraison', async ({ page }) => {
  // En cas d'échec, les erreurs de l'API et de la console disent pourquoi.
  page.on('response', async (r) => {
    if (r.url().includes('/v1/') && r.status() >= 400) console.log(`API ${r.status()} ${r.request().method()} ${r.url()} ${await r.text().catch(() => '')}`)
  })
  page.on('console', m => m.type() === 'error' && console.log(`console : ${m.text()}`))

  // 1. prospect et messages
  await page.goto('/prospects')
  await page.getByRole('button', { name: 'Ajouter' }).click()
  await page.getByLabel('Prénom').fill('Camille')
  await page.getByLabel('Nom', { exact: true }).fill('Essai')
  await page.getByLabel('Entreprise').fill('Laboratoire Essai')
  await page.getByLabel('Code postal').fill('21000')
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  const ligne = page.getByRole('row', { name: /Laboratoire Essai/ })
  await expect(ligne).toBeVisible()
  await ligne.getByRole('button').click()
  // recherche LinkedIn à la main : nouvel onglet sur la recherche de personnes (rien n'est chargé ici)
  await page.context().route('https://www.linkedin.com/**', r => r.fulfill({ body: 'ok' }))
  const [onglet] = await Promise.all([
    page.context().waitForEvent('page'),
    page.getByRole('menuitem', { name: 'Chercher sur LinkedIn' }).click()
  ])
  expect(onglet.url()).toBe('https://www.linkedin.com/search/results/people/?keywords=Laboratoire%20Essai')
  await onglet.close()
  await ligne.getByRole('button').click()
  await page.getByRole('menuitem', { name: 'Messages LinkedIn' }).click()
  await expect(page.getByText(/Merci Camille d'avoir accepté/)).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText(/sites ·/).first()).toBeVisible()
  await page.keyboard.press('Escape')

  // 2. client
  await page.goto('/clients')
  await page.getByRole('button', { name: 'Ajouter' }).click()
  await page.getByLabel('Nom (raison sociale)').fill('Laboratoire Essai')
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByRole('cell', { name: 'Laboratoire Essai' })).toBeVisible()

  // 3. configurateur : département 21 (défaut), aperçu et prix, commande
  await page.goto('/configurateur')
  await expect(page.getByText('sites distincts', { exact: true })).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText('39 € HT')).toBeVisible()
  // profil du fichier client (plan export terrain, lot 1 bis) : Terrain par défaut, colonnes de suivi comprises
  // v5.3 (R4.6) : structures seulement, aucun nom de praticien
  await expect(page.getByText(/Structure, Type, .*[Pp]raticiens, Événement, Que faire, Fiabilité, Valable jusqu'au, Votre client \?, Contacté le, Résultat/)).toBeVisible()
  await expect(page.getByText(/Praticien concerné/)).toHaveCount(0)
  await expect(page.getByText(/"profil": "Terrain"/)).toBeAttached()
  await page.getByRole('button', { name: 'Créer la commande' }).click()
  const modale = page.getByRole('dialog', { name: 'Créer la commande' })
  await modale.getByRole('combobox').first().click()
  await page.getByRole('option', { name: 'Laboratoire Essai' }).click()
  await modale.getByRole('checkbox').first().waitFor()   // la liste des clients se referme d'abord
  for (const c of await modale.getByRole('checkbox').all()) {
    await c.click()
    await expect(c).toHaveAttribute('aria-checked', 'true')
  }
  await modale.getByRole('button', { name: 'Créer la commande' }).click()
  await expect(page).toHaveURL(/\/commandes\/\d+/, { timeout: 60_000 })   // 1er aperçu complet : ≈ 20 s
  await expect(page.getByText('Brouillon')).toBeVisible()

  // 4. devis, puis payée
  await page.getByRole('button', { name: 'Produire le devis' }).click()
  await expect(page.getByRole('link', { name: 'Devis PDF' })).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText('Devis envoyé')).toBeVisible()
  await page.getByRole('button', { name: 'Changer le statut' }).click()
  await page.getByRole('menuitem', { name: 'Payée' }).click()
  await expect(page.getByText('Payée', { exact: true })).toBeVisible()

  // 5. fichier de contrôle, puis livraison (v5.3, R4.7 : filigrane du client, journal ligne par ligne) par le worker
  await page.getByRole('button', { name: 'Fichier de contrôle' }).click()
  await expect(page.getByText(/Tâche \d+/)).toBeVisible()
  worker()
  await expect(page.getByRole('link', { name: /^APERCU-/ }).first()).toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole('button', { name: 'Produire et livrer' })).toBeEnabled()
  await page.getByRole('button', { name: 'Produire et livrer' }).click()
  worker()
  await expect(page.getByRole('link', { name: /^cabinets-dentaires-.*\.xlsx$/ }).first()).toBeVisible({ timeout: 30_000 })
})
