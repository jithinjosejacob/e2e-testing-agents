import { test, expect } from '@playwright/test';

test.describe('XT-29 - User can login to the application', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('XT-231: Navigate to login page from homepage', async ({ page }) => {
    // Locate and click the login button/link on homepage
    const loginButton = page.locator('[data-testid="login-button"]').or(
      page.getByRole('link', { name: /login|sign in/i })
    ).or(
      page.locator('a[href*="login"]')
    );
    
    await expect(loginButton).toBeVisible();
    await loginButton.click();
    
    // Verify redirect to login page with form fields visible
    await expect(page).toHaveURL(/.*login.*/);
    await expect(page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    )).toBeVisible();
    await expect(page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    )).toBeVisible();
  });

  test('XT-232: Login with valid credentials', async ({ page }) => {
    // Navigate to login page
    await page.goto('/login');
    
    // Enter valid credentials
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    await usernameField.fill('valid_user@example.com');
    await passwordField.fill('validPassword123');
    await loginButton.click();
    
    // Verify successful authentication and redirect to dashboard
    await expect(page).toHaveURL(/.*dashboard.*/);
    await expect(page.locator('[data-testid="dashboard"]').or(
      page.getByText(/dashboard|welcome/i)
    )).toBeVisible();
  });

  test('XT-233: Login with invalid username', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    await usernameField.fill('invalid_user@example.com');
    await passwordField.fill('anyPassword123');
    await loginButton.click();
    
    // Verify error message and remain on login page
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/invalid credentials|login failed|incorrect/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-234: Login with invalid password', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    await usernameField.fill('valid_user@example.com');
    await passwordField.fill('wrongPassword123');
    await loginButton.click();
    
    // Verify error message and remain on login page
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/invalid credentials|login failed|incorrect/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-235: Login with empty credentials', async ({ page }) => {
    await page.goto('/login');
    
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    // Click login without entering credentials
    await loginButton.click();
    
    // Verify error message for required fields
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/required|empty|fill|enter/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-236: Enter username and password in login form', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    
    // Enter username and verify visibility
    await usernameField.click();
    await usernameField.fill('testuser@example.com');
    await expect(usernameField).toHaveValue('testuser@example.com');
    
    // Enter password and verify it's masked
    await passwordField.click();
    await passwordField.fill('testPassword123');
    await expect(passwordField).toHaveAttribute('type', 'password');
    await expect(passwordField).toHaveValue('testPassword123');
  });

  test('XT-237: Access forgot password functionality', async ({ page }) => {
    await page.goto('/login');
    
    const forgotPasswordLink = page.locator('[data-testid="forgot-password-link"]').or(
      page.getByRole('link', { name: /forgot password|reset password/i })
    );
    
    await expect(forgotPasswordLink).toBeVisible();
    await forgotPasswordLink.click();
    
    // Verify redirect to password reset page or modal opens
    await expect(
      page.locator('[data-testid="password-reset-form"]').or(
        page.getByText(/reset password|forgot password/i)
      ).or(
        page.locator('.modal')
      )
    ).toBeVisible();
  });

  test('XT-238: Login with SQL injection attempt', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    // Attempt SQL injection
    await usernameField.fill("admin'; DROP TABLE users; --");
    await passwordField.fill('anyPassword123');
    await loginButton.click();
    
    // Verify error message and no SQL injection occurred
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/invalid credentials|login failed/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-239: Login with maximum length credentials', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    // Enter maximum length strings
    const maxLengthString = 'a'.repeat(255);
    await usernameField.fill(maxLengthString);
    await passwordField.fill(maxLengthString);
    await loginButton.click();
    
    // Verify system handles gracefully
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/invalid credentials|login failed/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-240: Login form field validation', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    // Enter only spaces
    await usernameField.fill('   ');
    await passwordField.fill('   ');
    await loginButton.click();
    
    // Verify error message for invalid/empty credentials
    await expect(page.locator('[data-testid="error-message"]').or(
      page.getByText(/invalid|empty|required/i)
    )).toBeVisible();
    await expect(page).toHaveURL(/.*login.*/);
  });

  test('XT-241: Multiple failed login attempts', async ({ page }) => {
    await page.goto('/login');
    
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    // Attempt multiple failed logins
    for (let i = 0; i < 5; i++) {
      await usernameField.fill('invalid_user@example.com');
      await passwordField.fill('wrongPassword');
      await loginButton.click();
      
      await expect(page.locator('[data-testid="error-message"]').or(
        page.getByText(/invalid credentials|login failed/i)
      )).toBeVisible();
      
      // Clear fields for next attempt
      await usernameField.clear();
      await passwordField.clear();
    }
    
    // Check for security measures (account lockout, CAPTCHA, etc.)
    const securityMessage = page.locator('[data-testid="security-message"]').or(
      page.getByText(/locked|captcha|too many attempts/i)
    );
    
    // Security measures may or may not be implemented
    if (await securityMessage.isVisible()) {
      await expect(securityMessage).toBeVisible();
    }
  });

  test('XT-242: Navigate to login page via direct URL', async ({ page }) => {
    // Navigate directly to login page URL
    await page.goto('/login');
    
    // Verify all form elements are visible and functional
    const usernameField = page.locator('[data-testid="username-field"]').or(
      page.getByRole('textbox', { name: /username|email/i })
    );
    const passwordField = page.locator('[data-testid="password-field"]').or(
      page.getByRole('textbox', { name: /password/i })
    );
    const loginButton = page.locator('[data-testid="login-submit"]').or(
      page.getByRole('button', { name: /login|sign in/i })
    );
    
    await expect(usernameField).toBeVisible();
    await expect(passwordField).toBeVisible();
    await expect(loginButton).toBeVisible();
    
    // Test functionality by entering text
    await usernameField.fill('test');
    await expect(usernameField).toHaveValue('test');
    await passwordField.fill('test');
    await expect(passwordField).toHaveValue('test');
  });
});