import { test, expect } from '@playwright/test';

/**
 * actions.spec.ts — Tool-calling and action card UI tests.
 *
 * Covers:
 *   - get_employee_info → 'Actions Taken' card visible
 *   - create_ticket → TKT- ticket ID appears in the UI
 *   - generate_report → 'Actions Taken' card visible
 *   - query_knowledge_base → 'Actions Taken' card visible
 *   - Sidebar quick action buttons prefill the textarea
 *   - Action card is collapsible (expand/collapse JSON)
 *
 * Note: Each test waits up to 20 s for the LLM response since Groq/Gemini
 * can take 3–8 s. The waitForTimeout calls are intentionally generous.
 */

test.describe('Business Actions — Tool Calling', () => {

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('Employee lookup shows "Actions Taken" card', async ({ page }) => {
    /**
     * Asking 'Who is Amina Diallo?' triggers get_employee_info.
     * The MessageBubble renders an ActionResultCard with 'Actions Taken' text.
     */
    const input = page.locator('textarea');
    await input.fill('Who is Amina Diallo?');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Actions Taken')).toBeVisible({ timeout: 20000 });
  });

  test('Employee lookup card shows "Employee Lookup" badge', async ({ page }) => {
    /**
     * The ActionResultCard for get_employee_info displays the label 'Employee Lookup'
     * (mapped from the action name in ACTION_LABELS inside MessageBubble.tsx).
     */
    const input = page.locator('textarea');
    await input.fill('Who is Maya Rodriguez?');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Employee Lookup')).toBeVisible({ timeout: 20000 });
  });

  test('Ticket creation shows TKT- ID in the expanded action result', async ({ page }) => {
    /**
     * Creating a ticket causes create_ticket to run.
     * Expanding the action card should reveal the TKT-XXXX ticket ID.
     */
    const input = page.locator('textarea');
    await input.fill('Create a high priority ticket for VPN not working');
    await input.press('Enter');
    await page.waitForTimeout(12000);

    // The action card header should be visible
    await expect(page.locator('text=Actions Taken')).toBeVisible({ timeout: 20000 });

    // Click the card header to expand it and reveal the JSON payload
    await page.locator('text=Actions Taken').click();

    // TKT- should now be visible in the expanded JSON view
    await expect(page.locator('text=/TKT-/')).toBeVisible({ timeout: 5000 });
  });

  test('Ticket creation card shows "Ticket Created" badge', async ({ page }) => {
    /**
     * The ActionResultCard for create_ticket displays the 'Ticket Created' label.
     */
    const input = page.locator('textarea');
    await input.fill('Create a medium priority ticket for laptop screen issue');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Ticket Created')).toBeVisible({ timeout: 20000 });
  });

  test('Report generation shows "Actions Taken" card', async ({ page }) => {
    /**
     * 'Generate a sales report for Q2' triggers generate_report and the
     * ActionResultCard is rendered with the 'Actions Taken' header.
     */
    const input = page.locator('textarea');
    await input.fill('Generate a sales report for Q2');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Actions Taken')).toBeVisible({ timeout: 20000 });
  });

  test('Report generation card shows "Report Generated" badge', async ({ page }) => {
    /**
     * The ActionResultCard for generate_report displays 'Report Generated'.
     */
    const input = page.locator('textarea');
    await input.fill('Generate an engineering report for last 30 days');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Report Generated')).toBeVisible({ timeout: 20000 });
  });

  test('Leave policy query shows "Actions Taken" card', async ({ page }) => {
    /**
     * Asking about the leave policy triggers query_knowledge_base.
     */
    const input = page.locator('textarea');
    await input.fill('What is the leave policy?');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Actions Taken')).toBeVisible({ timeout: 20000 });
  });

  test('Policy query card shows "Policy Retrieved" badge', async ({ page }) => {
    /**
     * The ActionResultCard for query_knowledge_base displays 'Policy Retrieved'.
     */
    const input = page.locator('textarea');
    await input.fill('What is the expense policy?');
    await input.press('Enter');
    await page.waitForTimeout(12000);
    await expect(page.locator('text=Policy Retrieved')).toBeVisible({ timeout: 20000 });
  });

  test('Sidebar "Create Ticket" quick action prefills the textarea', async ({ page }) => {
    /**
     * Clicking 'Create Ticket' in the sidebar quick-action panel should
     * prefill the textarea with the ticket creation template string.
     */
    await page.locator('button:has-text("Create Ticket")').click();
    const input = page.locator('textarea');
    const value = await input.inputValue();
    expect(value.length).toBeGreaterThan(0);
    expect(value.toLowerCase()).toContain('ticket');
  });

  test('Sidebar "Employee Lookup" quick action prefills the textarea', async ({ page }) => {
    /**
     * Clicking 'Employee Lookup' prefills the input with a lookup template.
     */
    await page.locator('button:has-text("Employee Lookup")').click();
    const input = page.locator('textarea');
    const value = await input.inputValue();
    expect(value.length).toBeGreaterThan(0);
  });

  test('Sidebar "Generate Report" quick action prefills the textarea', async ({ page }) => {
    /**
     * Clicking 'Generate Report' prefills the input with a report template.
     */
    await page.locator('button:has-text("Generate Report")').click();
    const input = page.locator('textarea');
    const value = await input.inputValue();
    expect(value.length).toBeGreaterThan(0);
    expect(value.toLowerCase()).toContain('report');
  });

  test('Sidebar "Search Policies" quick action prefills the textarea', async ({ page }) => {
    /**
     * Clicking 'Search Policies' prefills the input with a policy template.
     */
    await page.locator('button:has-text("Search Policies")').click();
    const input = page.locator('textarea');
    const value = await input.inputValue();
    expect(value.length).toBeGreaterThan(0);
  });

  test('Action card is collapsible — expands and collapses JSON', async ({ page }) => {
    /**
     * The ActionResultCard is collapsed by default. Clicking it shows JSON,
     * clicking again hides it.
     */
    const input = page.locator('textarea');
    await input.fill('Who is Maya Rodriguez?');
    await input.press('Enter');
    await page.waitForTimeout(12000);

    // Card header should be visible (collapsed by default)
    const cardHeader = page.locator('text=Actions Taken');
    await expect(cardHeader).toBeVisible({ timeout: 20000 });

    // Expand
    await cardHeader.click();
    // JSON pre block should now be visible
    await expect(page.locator('pre').first()).toBeVisible({ timeout: 3000 });

    // Collapse again
    await cardHeader.click();
    await expect(page.locator('pre').first()).not.toBeVisible({ timeout: 3000 });
  });

});
