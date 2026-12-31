$\global\def\foo{x}\foo$
$\long\def\foo{x}\foo$
$\def\foo#1{#1^2}\foo{x}$
$\gdef\foo#1{#1^2}\foo{x}$
$\edef\foo#1{#1^2}\foo{x}$
$\xdef\foo#1{#1^2}\foo{x}$
$\let\foo=\alpha\foo$
$\futurelet\foo ab\foo$
$\noexpand x$
$\expandafter x\alpha$
$\char65$
$\newcommand{\foo}[1]{#1^2}\foo{x}$
$\newcommand{\foo}{y}\renewcommand{\foo}[1]{#1^2}\foo{x}$
$\providecommand{\foo}[1]{#1^2}\foo{x}$
$\bgroup x\egroup$
$\bgroup x\egroup$
