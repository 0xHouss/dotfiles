" Scilab /* ... */ block comments (Scilab 6+). Neovim's syntax/scilab.vim dates
" from 2002 and only knows // line comments.
syn region scilabBlockComment start="/\*" end="\*/" contains=scilabTodo
hi def link scilabBlockComment Comment
