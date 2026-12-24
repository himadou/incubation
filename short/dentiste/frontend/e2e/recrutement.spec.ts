// Page Recrutement : labos fictifs (e2e/labos_essai.py), point de référence et rayon, préréglage, URL, fiche.
// Un labo opposé à la diffusion commerciale ne doit jamais apparaître : seul le compteur d'exclus le signale.
import { execSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const ici = fileURLToPath(new URL('.', import.meta.url))

test('recrutement : rayon, préréglage, fiche, exclusion des oppositions', async ({ page }) => {
  test.setTimeout(420_000)   // premier calcul du portrait : environ une minute, plus sur une machine occupée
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

  // export Excel : tous les labos filtrés (le lien porte les filtres de la page)
  const lien = await page.getByRole('link', { name: 'Export Excel' }).getAttribute('href')
  expect(lien).toContain('/v1/labos/export?')
  expect(lien).toContain('ref_code_postal=21000')
  const xlsx = await page.request.get(lien!)
  expect(xlsx.status()).toBe(200)
  expect(xlsx.headers()['content-type']).toContain('spreadsheetml')

  // R7.3 : carte de la concurrence, mêmes filtres ; le labo opposé n'y est pas non plus
  const carte = await (await page.request.get('http://127.0.0.1:8001/v1/labos/carte?ref_code_postal=21000&rayon_km=60')).json()
  expect(carte.points.map((p: { nom: string }) => p.nom)).not.toContain('LABO ESSAI OPPOSE')
  await page.getByRole('tab', { name: 'Carte' }).click()
  await expect(page.getByTestId('carte-labos')).toBeVisible()
  await expect(page.getByText(`${carte.points.length} labo`)).toBeVisible()
  await expect(page.locator('[data-testid="carte-labos"] path.leaflet-interactive')).toHaveCount(carte.points.length + 2)   // + rayon et point de référence
  await page.getByRole('tab', { name: 'Liste' }).click()

  // rayon réduit : le labo de Beaune (≈ 37 km) sort
  await page.goto('/recrutement?ref_code_postal=21000&rayon_km=10')
  await expect(page.getByText('1 labo dans un rayon de 10 km')).toBeVisible()
  // alias du brief : « rayon » pour rayon_km
  await page.goto('/recrutement?ref_code_postal=21000&rayon=10')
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
  // zone active : cabinets nouveaux autour du labo (historique RPPS réel, lié en lecture), ou son absence dite
  await expect(fiche.getByRole('heading', { name: 'Zone active' })).toBeVisible()
  await expect(fiche.getByText(/à moins de 60 km d'un établissement|Aucun historique RPPS publié/)).toBeVisible()
  await page.keyboard.press('Escape')

  // période de la zone active dans l'URL (si un historique est publié)
  const liste = await (await page.request.get('http://127.0.0.1:8001/v1/labos')).json()
  if (liste.zone_active.disponible) {
    const periode = page.getByRole('combobox', { name: 'Période' })
    await expect(page.getByRole('button', { name: 'Zone active' })).toBeVisible()   // colonne triable
    await periode.click()
    await page.getByRole('option', { name: '3 mois' }).click()
    await expect(page).toHaveURL(/periode_jours=90/)
  }

  // réinitialiser garde le point et le rayon
  await page.getByRole('button', { name: 'Réinitialiser les filtres' }).click()
  await expect(page.getByText('2 labos dans un rayon de 60 km')).toBeVisible()

  // recrutement groupé : cocher, ajouter à Prospects avec un motif ; le statut passe à « Dans Prospects »
  await page.getByRole('checkbox', { name: 'Sélectionner LABO ESSAI CERTAIN' }).check()
  await page.getByRole('button', { name: 'Ajouter à Prospects' }).click()
  const modale = page.getByRole('dialog', { name: 'Ajouter à Prospects' })
  await modale.getByRole('textbox').fill('Essai : zone de Dijon')
  await modale.getByRole('button', { name: 'Ajouter', exact: true }).click()
  await expect(page.getByText('1 labo ajouté aux prospects', { exact: true })).toBeVisible()
  await expect(page.getByRole('row', { name: /LABO ESSAI CERTAIN/ }).getByText('Dans Prospects')).toBeVisible()
  await expect(page.getByRole('checkbox', { name: 'Sélectionner LABO ESSAI CERTAIN' })).toBeDisabled()

  // fiche : recruter un labo, saisir un signal (source obligatoire) ; le score se met à jour
  await page.getByRole('button', { name: 'JEAN ESSAI PROTHESE DENTAIRE' }).click()
  const fiche2 = page.getByRole('dialog')
  await fiche2.getByRole('button', { name: 'Recruter (ajouter aux prospects)' }).click()
  await expect(page.getByText('Ajouté aux prospects', { exact: true })).toBeVisible()
  await expect(fiche2.getByRole('link', { name: 'Voir dans Prospects' })).toBeVisible()
  await fiche2.getByRole('button', { name: 'Ajouter', exact: true }).click()
  await expect(fiche2.getByRole('button', { name: 'Enregistrer le signal' })).toBeDisabled()
  await fiche2.getByPlaceholder(/https/).fill('https://exemple.fr/offre-essai')
  await fiche2.getByRole('button', { name: 'Enregistrer le signal' }).click()
  await expect(fiche2.getByText('Prospection active (saisie à la main) : Offre d\'essai')).toBeVisible()
  await page.keyboard.press('Escape')

  // Prospects : un prospect par labo, avec le motif ; retour à la fiche du labo
  await page.goto('/prospects')
  const ligne = page.getByRole('row', { name: /LABO ESSAI CERTAIN/ })
  await expect(ligne.getByText('Essai : zone de Dijon')).toBeVisible()
  await ligne.getByRole('button').click()
  await page.getByRole('menuitem', { name: 'Fiche du labo (Recrutement)' }).click()
  await expect(page.getByRole('dialog').getByText('Pourquoi ce score')).toBeVisible()
  await expect(page.getByRole('dialog').getByRole('link', { name: 'Voir dans Prospects' })).toBeVisible()

  // la fiche d'un labo opposé n'existe pas pour l'interface
  const r = await page.request.get('http://127.0.0.1:8001/v1/labos/900000003')
  expect(r.status()).toBe(404)
  const rec = await page.request.post('http://127.0.0.1:8001/v1/labos/900000003/recruter', { data: {} })
  expect(rec.status()).toBe(404)

  // Historique : « Labos à proximité » ouvre la page avec le cabinet comme point de référence
  await page.goto('/historique')
  const bouton = page.getByRole('link', { name: 'Labos à proximité' }).first()
  if (await bouton.count()) {
    await bouton.click()
    await expect(page).toHaveURL(/ref_structure=/)
    await expect(page.getByText(/dans un rayon de 40 km autour de/)).toBeVisible()
  }

  // Historique : vue « Mouvements » par défaut, zone d'Argentan et 40 km ; l'export suit la zone, le tri et les filtres
  await page.goto('/historique')
  // résumé de la zone : ce qui bouge et où, sans fiabilité ; le courriel se copie depuis la carte
  await expect(page.getByText(/Portrait de la zone, du/)).toBeVisible({ timeout: 180_000 })   // premier calcul sur l'archive réelle
  const voir = page.getByRole('button', { name: 'Voir les messages' })
  if (await voir.isVisible()) {
    await voir.click()
    await expect(page.getByText(/voici ce qui a bougé dans les cabinets dentaires/).first()).toBeVisible()
    await expect(page.getByText(/^LinkedIn : note d'invitation \(\d+ caractères\)/)).toBeVisible()
    await expect(page.getByRole('link', { name: /^Fichier Excel/ })).toHaveCount(0)
    for (const etape of ['3. Test', '4. Fichier complet']) {
      await page.getByRole('button', { name: etape }).click()
      await expect(page.getByText(/Comme convenu, voici|Moins de 3 changements à montrer/).first()).toBeVisible({ timeout: 60_000 })
      await expect(page.getByText(/^LinkedIn : note d'invitation/)).toHaveCount(0)
    }
    await page.getByRole('button', { name: 'Masquer les messages' }).click()
  }
  const ouvrir = page.getByRole('button', { name: 'Export XLSX' })
  const telecharger = page.getByRole('link', { name: /^Télécharger/ })
  const lienExport = async () => {
    await ouvrir.click()
    const href = await telecharger.getAttribute('href') ?? ''
    await page.keyboard.press('Escape')
    await expect(telecharger).toBeHidden()
    return href
  }
  // v5.3 (R4.5) : la version client exporte les signaux de structures de la zone (profil Terrain par défaut)
  let href = await lienExport()
  expect(href).toContain('/v1/signaux/export?profil=Terrain&commune=61006&rayon_km=40')
  const signaux = await page.request.get(href)
  expect(signaux.status()).toBe(200)
  expect(signaux.headers()['content-type']).toContain('spreadsheetml')
  await ouvrir.click()
  const dialogue = page.getByRole('dialog')
  await expect(dialogue.getByText(/Lisez-moi, Signaux, Indices par commune, Guide/)).toBeVisible()
  await dialogue.getByRole('radio', { name: 'Complet' }).click()
  await expect(telecharger).toHaveAttribute('href', /profil=Complet/)
  await page.keyboard.press('Escape')
  // une autre commune : un code postal qui n'en a qu'une la choisit
  await page.getByLabel('Code postal du labo').fill('21000')
  await expect.poll(lienExport).toContain('commune=21231')
  // version interne : l'historique lisible, avec les filtres de la page ; profils enregistrés
  await page.getByRole('combobox', { name: 'Tri' }).click()
  await page.getByRole('option', { name: "Départs d'abord" }).click()
  await page.getByRole('checkbox', { name: "Afficher l'administratif" }).click()
  await ouvrir.click()
  await dialogue.getByRole('radio', { name: 'Interne' }).click()
  await expect(dialogue.getByText('Ne pas transmettre', { exact: true })).toBeVisible()
  await expect(telecharger).toHaveAttribute('href', /evenements\/export\?version=interne.*tri=depart.*administratif=true/)
  await dialogue.getByRole('button', { name: 'Dupliquer et modifier' }).click()
  await dialogue.getByLabel('Nom du profil').fill('Labo essai')
  const lignes = dialogue.getByRole('group', { name: /Colonnes de « À faire »/ })
  await expect(lignes.getByRole('button', { name: 'Retirer' }).last()).toBeDisabled()                 // id_mouvement
  await dialogue.getByRole('button', { name: 'Enregistrer le profil' }).click()
  await expect(telecharger).toHaveAttribute('href', /profil=Labo\+essai/)
  const fichier = await page.request.get(await telecharger.getAttribute('href') ?? '')
  expect(fichier.status()).toBe(200)
  await page.reload()
  await ouvrir.click()
  await expect(telecharger).toHaveAttribute('href', /version=interne.*profil=Labo\+essai/)
  await page.getByRole('button', { name: 'Rétablir les réglages par défaut' }).click()
  await expect(telecharger).toHaveAttribute('href', /\/v1\/signaux\/export\?profil=Terrain/)
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'France entière' }).click()
  await expect.poll(lienExport).not.toContain('commune=')
  // la vue brute reste là pour vérifier un cas
  await page.getByRole('tab', { name: 'Événements RPPS' }).click()
  await expect(page.getByText(/\d+ événement\(s\)/)).toBeVisible()
  await expect(ouvrir).toBeHidden()
  await page.getByRole('tab', { name: 'Mouvements' }).click()
  // aide : une fenêtre qu'on lit puis qu'on ferme (plus de tooltip qui déborde)
  const aideMaj = page.getByRole('button', { name: 'Aide : Mettre à jour' })
  await aideMaj.click()
  const fenetre = page.getByRole('dialog')
  await expect(fenetre.getByText(/nouvelle extraction/)).toBeVisible()
  await fenetre.getByRole('button', { name: 'Fermer' }).click()
  await expect(fenetre).toBeHidden()
  const aideInstallation = page.getByRole('button', { name: 'Aide : Installation' }).first()
  if (await aideInstallation.count()) {
    await aideInstallation.click()
    await expect(page.getByRole('dialog').getByText('Que faire', { exact: true })).toBeVisible()
    await expect(page.getByRole('dialog').getByText('À vérifier', { exact: true })).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).toBeHidden()
  }

  // alias du brief : « ?evenement=<id>&rayon=… » (le point d'un événement est sa structure RPPS)
  const evenements = await (await page.request.get('http://127.0.0.1:8001/v1/evenements?type=apparu&limite=1')).json()
  if (evenements.length) {
    await page.goto(`/recrutement?evenement=${evenements[0].id_structure}&rayon=25`)
    await expect(page.getByText(/dans un rayon de 25 km autour de/)).toBeVisible()
  }

  // « Mettre à jour » : met en file un import France pour le worker (absent ici : la tâche reste en attente),
  // le bouton attend la fin ; un second clic ou un rechargement ne double pas l'import
  await page.goto('/recrutement')
  await page.getByRole('button', { name: 'Mettre à jour' }).click()
  await expect(page.getByRole('button', { name: 'Mise à jour…' })).toBeDisabled()
  const etat = await (await page.request.get('http://127.0.0.1:8001/v1/labos/etat-import')).json()
  expect(etat.tache_en_cours).toBeTruthy()
  await page.reload()
  await expect(page.getByRole('button', { name: 'Mise à jour…' })).toBeDisabled()
  const encore = await (await page.request.post('http://127.0.0.1:8001/v1/labos/import')).json()
  expect(encore.id).toBe(etat.tache_en_cours)
})
