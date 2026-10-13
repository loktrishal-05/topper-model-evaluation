// Export an explicit frontend-only preview; the normal build enables authentication.
const { spawnSync } = require('node:child_process');
const result = spawnSync(process.execPath, [require.resolve('next/dist/bin/next'), 'build'], {
  stdio: 'inherit',
  env: { ...process.env, NEXT_PUBLIC_FRONTEND_PREVIEW: 'true' },
});
if (result.error) throw result.error;
process.exit(result.status ?? 1);
