// Page Recrutement : labos fictifs (e2e/labos_essai.py), point de référence et rayon, préréglage, URL, fiche.
// Un labo opposé à la diffusion commerciale ne doit jamais apparaître : seul le compteur d'exclus le signale.
import { execSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const ici = fileURLToPath(new URL('.', import.meta.url))

test('recrutement : rayon, préréglage, fiche, exclusion des oppositions', async ({ page }) => {
  page.on('response', async (r) => {
    if (r.url().includes('/v1/') && r.status() >= 400) console.log(`API ${r.status()} ${r.url()} ${await r.text().catch(() => '')}`)
  })
  execSync('uv run python e2e/labos_essai.py', {
    cwd: `${ici}..`, env: { ...process.env, PROSPECTION_DATA_DIR: `${ici}../.e2e-data` }, stdio: 'ignore'
  })

  // lien partagé : point de référence et rayon dans l'URL
  await page.goto('/recrutement?ref_code_postal=21000&rayon_km=60')
  await expect(page.getByText('2 labos dans un rayon de 60 km autour de code postal 21000')).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText(/1 exclu \(opposition/)).toBeVisible()
  await expect(page.getByText('LABO ESSAI OPPOSE')).toHaveCount(0)
  await expect(page.locator('tbody tr').first()).toContainText('LABO ESSAI CERTAIN')   // score le plus haut d'abord

  // rayon réduit : le labo de Beaune (≈ 37 km) sort
  await page.goto('/recrutement?ref_code_postal=21000&rayon_km=10')
  await expect(page.getByText('1 labo dans un rayon de 10 km')).toBeVisible()

  // préréglage « Cœur de cible » : 3 à 9 salariés, société, indépendant ; les filtres passent dans l'URL
  await page.goto('/recrutement?ref_code_postal=21000&rayon_km=60')
  await page.getByRole('button', { name: 'Cœur de cible' }).click()
  await expect(page.getByText('1 labo dans un rayon de 60 km')).toBeVisible()
  await expect(page).toHaveURL(/tranche=02&tranche=03/)
  await expect(page.getByText('JEAN ESSAI PROTHESE DENTAIRE')).toHaveCount(0)

  // fiche latérale : source, score détaillé, établissement et distance
  await page.getByRole('button', { name: 'LABO ESSAI CERTAIN' }).click()
  const fiche = page.getByRole('dialog')
  await expect(fiche.getByText('Pourquoi ce score')).toBeVisible()
  await expect(fiche.getByText('3 à 9 salariés (2024)')).toBeVisible()
  await expect(fiche.getByText(/Source : Sirene/)).toBeVisible()
  await expect(fiche.getByText(/1 RUE DE L'ESSAI 21000/)).toBeVisible()
  await page.keyboard.press('Escape')

  // réinitialiser garde le point et le rayon
  await page.getByRole('button', { name: 'Réinitialiser les filtres' }).click()
  await expect(page.getByText('2 labos dans un rayon de 60 km')).toBeVisible()

  // la fiche d'un labo opposé n'existe pas pour l'interface
  const r = await page.request.get('http://127.0.0.1:8001/v1/labos/900000003')
  expect(r.status()).toBe(404)
})
