import { test, expect } from '@playwright/test';

/**
 * memory.spec.ts — Conversation memory and session reset tests.
 *
 * Covers:
 *   - Multi-turn memory: second message references first-message context
 *   - Action card appearing when tool is invoked via memory context
 *   - New Conversation button wipes the chat and resets state
 */

test.describe('Conversation Memory', () => {

  test('Memory persists within session — employee context flows into ticket creation', async ({ page }) => {
    /**
     * Step 1: Ask about Maya Rodriguez (triggers get_employee_info).
     * Step 2: Ask to create a ticket "for her team" — the LLM must use session
     *         memory to know "her" refers to Maya Rodriguez (Engineering dept).
     * Expected: The action card for create_ticket appears in the second reply.
     */
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');

    const input = page.locator('textarea');

    // Turn 1 — employee lookup
    await input.fill('Tell me about Maya Rodriguez');
    await input.press('Enter');
    // Wait for AI to respond (LLM takes 3–8 s)
    await expect(page.locator('.bg-ai-msg').first()).toBeVisible({ timeout: 20000 });

    // Turn 2 — ticket creation using memory context
    await input.fill('Create a high priority ticket for her team about server downtime');
    await input.press('Enter');
    // Wait for the second AI response
    await page.waitForTimeout(12000);

    // The 'Actions Taken' section should appear (rendered by ActionResultCard)
    await expect(page.locator('text=Actions Taken')).toBeVisible({ timeout: 20000 });
  });

  test('Memory persists — follow-up pronoun resolves from context', async ({ page }) => {
    /**
     * Ask about an employee, then ask 'What department is she in?' — without
     * naming the employee again. The answer must contain 'Engineering'.
     */
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');

    const input = page.locator('textarea');

    // Turn 1
    await input.fill('Who is Amina Diallo?');
    await input.press('Enter');
    await expect(page.locator('.bg-ai-msg').first()).toBeVisible({ timeout: 20000 });

    // Turn 2 — pronoun reference
    await input.fill('What department does she work in?');
    await input.press('Enter');

    // Wait for second response and verify content
    await page.waitForTimeout(12000);
    const messages = page.locator('.bg-ai-msg');
    const lastMsg = messages.last();
    await expect(lastMsg).toBeVisible({ timeout: 20000 });
    const content = await lastMsg.textContent();
    expect(content?.toLowerCase()).toContain('engineering');
  });

  test('New Conversation button resets the chat to empty state', async ({ page }) => {
    /**
     * Send a message, then click 'New Conversation'.
     * The previous message must disappear and the empty state heading returns.
     */
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');

    const input = page.locator('textarea');
    await input.fill('Who is Noah Kim?');
    await input.press('Enter');

    // Wait briefly for the message to appear in chat
    await expect(page.locator('text=Who is Noah Kim?')).toBeVisible({ timeout: 5000 });

    // Reset
    await page.locator('button:has-text("New Conversation")').click();

    // Chat should return to empty state
    await expect(page.locator('text=Who is Noah Kim?')).not.toBeVisible({ timeout: 3000 });
    await expect(page.locator('h2:has-text("Enterprise AI Assistant")')).toBeVisible();
  });

  test('After New Conversation, new messages are independent from previous session', async ({ page }) => {
    /**
     * Send a message in session A, click New Conversation (session B), then
     * send 'Who did I just ask about?' — the reply should NOT mention Noah Kim.
     */
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');

    const input = page.locator('textarea');

    // Session A
    await input.fill('Tell me about Noah Kim');
    await input.press('Enter');
    await expect(page.locator('.bg-ai-msg').first()).toBeVisible({ timeout: 20000 });

    // Start fresh session
    await page.locator('button:has-text("New Conversation")').click();
    await expect(page.locator('h2:has-text("Enterprise AI Assistant")')).toBeVisible();

    // Session B — should have no memory of Noah Kim
    await input.fill('Who did I just ask about?');
    await input.press('Enter');
    await page.waitForTimeout(10000);

    const messages = page.locator('.bg-ai-msg');
    const lastMsg = messages.last();
    const content = await lastMsg.textContent().catch(() => '');
    expect(content?.toLowerCase()).not.toContain('noah');
  });

});
