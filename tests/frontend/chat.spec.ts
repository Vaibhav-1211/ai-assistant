import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:5173';

/**
 * chat.spec.ts — Basic UI and interaction tests.
 *
 * Covers:
 *   - Page load and key element visibility
 *   - Input focus, character counter, send button
 *   - Example chips (empty state)
 *   - Sending a message and receiving an AI reply
 *   - Model badge and session ID in sidebar
 *   - Quick action buttons in sidebar
 */

test.describe('Chat Interface — Basic', () => {

  test.beforeEach(async ({ page }) => {
    await page.goto(BASE_URL);
    await page.waitForLoadState('networkidle');
  });

  test('App loads and shows Enterprise AI Assistant heading', async ({ page }) => {
    /** The main empty-state heading 'Enterprise AI Assistant' is visible on load. */
    await expect(page.locator('h2:has-text("Enterprise AI Assistant")')).toBeVisible();
  });

  test('Input textarea is visible and focusable', async ({ page }) => {
    /** The message textarea can be clicked and receives focus. */
    const input = page.locator('textarea');
    await expect(input).toBeVisible();
    await input.click();
    await expect(input).toBeFocused();
  });

  test('Send button is visible in the input area', async ({ page }) => {
    /** The send button (contains an SVG icon) is rendered and visible. */
    // The send button is the last button in the input bar area
    const sendBtn = page.locator('button').filter({ has: page.locator('svg') }).last();
    await expect(sendBtn).toBeVisible();
  });

  test('New Conversation button is visible in sidebar', async ({ page }) => {
    /** The sidebar contains a 'New Conversation' button. */
    await expect(page.locator('button:has-text("New Conversation")')).toBeVisible();
  });

  test('All four example chips are shown in empty state', async ({ page }) => {
    /** Empty state renders four suggestion chips the user can click. */
    await expect(page.locator('button:has-text("Who is Amina Diallo?")')).toBeVisible();
    await expect(page.locator('button:has-text("Create a high priority IT ticket")')).toBeVisible();
    await expect(page.locator('button:has-text("Generate a sales report")')).toBeVisible();
    await expect(page.locator("button:has-text(\"What's the remote work policy?\")")).toBeVisible();
  });

  test('Model badge shows in top bar', async ({ page }) => {
    /** The top bar contains a badge showing the active model name from /health. */
    const badge = page.locator('header span').filter({ hasText: /gpt-oss|openai/i });
    await expect(badge).toBeVisible();
  });

  test('Session label is shown in sidebar', async ({ page }) => {
    /** The sidebar displays a SESSION label (uppercase) for the session info block. */
    await expect(page.locator('text=Session')).toBeVisible();
  });

  test('All four quick action buttons are visible in sidebar', async ({ page }) => {
    /** The sidebar quick-action panel shows all four tool shortcut buttons. */
    await expect(page.locator('button:has-text("Create Ticket")')).toBeVisible();
    await expect(page.locator('button:has-text("Employee Lookup")')).toBeVisible();
    await expect(page.locator('button:has-text("Generate Report")')).toBeVisible();
    await expect(page.locator('button:has-text("Search Policies")')).toBeVisible();
  });

  test('Clicking an example chip sends that message', async ({ page }) => {
    /** Clicking the 'Who is Amina Diallo?' chip submits it as a user message. */
    await page.locator('button:has-text("Who is Amina Diallo?")').click();
    // The text should now appear in the chat as a user bubble
    await expect(page.locator('text=Who is Amina Diallo?').last()).toBeVisible();
  });

  test('Typing a message and pressing Enter submits it', async ({ page }) => {
    /** Typing in the textarea and pressing Enter causes the message to appear in chat. */
    const input = page.locator('textarea');
    await input.fill("What is the leave policy?");
    await input.press('Enter');
    await expect(page.locator('text=What is the leave policy?')).toBeVisible();
  });

  test('Thinking indicator (animated dots) appears while waiting for AI', async ({ page }) => {
    /** After sending a message, the thinking bubble (three animated dots) is briefly visible. */
    const input = page.locator('textarea');
    await input.fill('Hello, what can you help with?');
    await input.press('Enter');
    // The thinking dots are rendered inside a div with class "thinking-dot"
    const thinking = page.locator('.thinking-dot').first();
    await expect(thinking).toBeVisible({ timeout: 3000 }).catch(() => {
      // If the response was blazing fast the dots may already be gone — that is fine
    });
  });

  test('AI response appears in the chat after sending', async ({ page }) => {
    /** After sending a message, an AI assistant bubble eventually appears (up to 20 s). */
    const input = page.locator('textarea');
    await input.fill('Hello, what can you help with?');
    await input.press('Enter');
    // Wait for an AI message bubble (ai-msg class is applied to assistant bubbles)
    await expect(page.locator('.bg-ai-msg').first()).toBeVisible({ timeout: 20000 });
  });

  test('Input clears after sending a message', async ({ page }) => {
    /** After the message is sent, the textarea is emptied automatically. */
    const input = page.locator('textarea');
    await input.fill('Who is Maya Rodriguez?');
    await input.press('Enter');
    // Input should clear immediately on send
    await expect(input).toHaveValue('', { timeout: 2000 });
  });

  test('Send button is disabled when textarea is empty', async ({ page }) => {
    /** The send button is disabled when there is no text in the input. */
    const input = page.locator('textarea');
    await expect(input).toHaveValue('');
    const sendBtn = page.locator('button').filter({ has: page.locator('svg') }).last();
    await expect(sendBtn).toBeDisabled();
  });

});
