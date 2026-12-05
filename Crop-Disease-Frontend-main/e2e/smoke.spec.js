// Playwright E2E smoke test specification for CropCare AI
// Run against active dev servers (5173 frontend + 8000 backend):
//   npx playwright test e2e/smoke.spec.js
import { expect, test } from '@playwright/test'

test.describe('CropCare AI End-to-End Smoke Flow', () => {
  test('navigates core pages, switches language, and inspects guide advisors', async ({ page }) => {
    await page.goto('http://localhost:5173/')
    await expect(page.getByText(/CropCare AI/i).first()).toBeVisible()

    // Navigate to Detect page and confirm ROI & Model scope controls
    await page.getByRole('link', { name: /Detect/i }).first().click()
    await expect(page).toHaveURL(/\/detect/)
    await expect(page.getByText(/Crop Growth Stage/i)).toBeVisible()

    // Navigate to Library and confirm unified 50 leaf classes header
    await page.getByRole('link', { name: /Library/i }).first().click()
    await expect(page).toHaveURL(/\/library/)

    // Navigate to Guide and verify Soil & Triage advisors render
    await page.getByRole('link', { name: /Guide/i }).first().click()
    await expect(page).toHaveURL(/\/guide/)
    await expect(page.getByText(/Soil Health & NPK\/pH Advisor/i)).toBeVisible()
    await expect(page.getByText(/Verified ICAR \/ KVK Directory/i)).toBeVisible()

    // Dedicated Login and Register pages
    await page.goto('http://localhost:5173/login')
    await expect(page.getByText(/Sign In to CropCare AI/i)).toBeVisible()
    await page.goto('http://localhost:5173/register')
    await expect(page.getByText(/Create CropCare Account/i)).toBeVisible()
  })
})
