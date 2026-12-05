-- Lean 4: infoview (proof goals), unicode input, LSP. Needs `lean` from elan
-- on PATH (~/.elan/bin, added in bash/.config/bash/envs).
return {
  "Julian/lean.nvim",
  event = { "BufReadPre *.lean", "BufNewFile *.lean" },
  init = function()
    vim.g.lean_config = { mappings = true }
  end,
}
