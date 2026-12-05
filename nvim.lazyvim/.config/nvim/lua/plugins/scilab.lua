-- Scilab (.sci/.sce) completion, hover docs, signature help and go-to-definition.
-- The server is ~/.local/bin/scilab-lsp: it starts a headless Scilab with the
-- LSP toolbox from the VS Code extension (Scilab 2026.x has no built-in LSP).

-- That server only completes names defined in its own Scilab session: it does
-- not read the files you open. So when it attaches to a buffer, and after each
-- save, load every .sci of the buffer's folder into that session (getd).
-- getd also runs the top-level code of those .sci files, never of .sce scripts.
local function load_folder(client, bufnr)
  local dir = vim.fs.dirname(vim.api.nvim_buf_get_name(bufnr))
  if not dir or dir == "" then
    return
  end
  -- Scilab strings escape " by doubling it; a failing file must not stop the rest
  local cmd = string.format('try, getd("%s"); catch, lasterror(); end', (dir:gsub('"', '""')))
  client:request("workspace/executeCommand", { command = cmd }, function() end, bufnr)
end

return {
  {
    "neovim/nvim-lspconfig",
    opts = {
      servers = {
        scilab = {
          mason = false,
          cmd = { vim.fn.expand("~/.local/bin/scilab-lsp") },
          filetypes = { "scilab" },
          root_markers = { ".git" },
          on_attach = function(client, bufnr)
            load_folder(client, bufnr)
            vim.api.nvim_create_autocmd("BufWritePost", {
              buffer = bufnr,
              callback = function()
                load_folder(client, bufnr)
              end,
            })
          end,
        },
      },
    },
  },
}
