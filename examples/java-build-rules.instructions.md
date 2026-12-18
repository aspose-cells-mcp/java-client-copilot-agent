# Java build rules

**Before writing any Java, read `examples/error-correction.md` in this workspace and follow its rules
J0–J9.** That file has the worked wrong/right example for each rule. The mandatory parts are repeated
here so they apply even if you do not open it.

**These rules tell you _how_ to write code, not _whether_ to include it.** If a question asks how to
perform a task, answer it with a working example. Never fall back to a prose-only answer, a fragment or
a list of type names in order to avoid the risk of a compiler error — an answer with no code where code
was asked for does not answer the task. Prose alone is right only for genuinely conceptual
questions ("what is X", "what is the difference between X and Y"), where an example would not be the
natural response.

For build verification, copy every fenced `java` block and compile it **on its own**, as the only source
file of a fresh project, saved as `<PublicClassName>.java`. Nothing carries over from another block or
from your prose.

| Setting | Value |
| --- | --- |
| JDK | 17 or newer |
| `--release` | `17` (Java 17 language and API) |
| Lint | `-Xlint:deprecation,removal,unchecked,rawtypes` |
| Warnings | treated as errors (`-Werror`) |
| Dependencies | only `com.aspose:aspose-cells:26.12` and the JDK |

Every block must therefore:

- **J0** — exist. A "how do I…" question is answered with a compiling example, not a description of
  which types to use. Omitting code to stay safe is a failed answer, not a cautious one.
- **J1** — be a complete, runnable program: exactly one top-level `public class` that declares
  `public static void main(String[] args) throws Exception`. Helper types go after it without
  `public`, or inside it as `static` nested types. No `package` declaration. Documentation examples
  are loose fragments; never paste one as the answer.
- **J2** — import every type it uses with explicit single-type imports from its real package. The
  spreadsheet API is `com.aspose.cells` (`Workbook`, `Worksheet`, `Cells`, `Cell`, `Style`, `Font`,
  `Color`, `SaveFormat`, `PdfSaveOptions`…). Aspose.Cells has its own `Color` and `Font`: never import
  `java.awt.Color` or `java.awt.Font` for spreadsheet formatting (`Color.getRed()`, not `Color.RED`).
  No wildcard imports.
- **J3** — stand alone: declare every identifier it references, including the `dataDir`, `sourceDir`
  and `outputDir` that documentation fragments use (`String dataDir = "./"`), and repeat its own imports
  and setup even when an earlier block already showed them.
- **J4** — handle checked exceptions: `main` and every helper method that calls Aspose.Cells or opens
  files declares `throws Exception`.
- **J5** — not reuse an Aspose.Cells type name for its own class (`Workbook`, `Chart`, `Style`…). Name
  the public class after the task, for example `ConvertExcelToPdf`.
- **J6** — compile without warnings: no deprecated or for-removal APIs, no raw generic types (for
  example a raw `Iterator` over `Cells`), no unchecked conversions. Target Java 17: no unnamed classes,
  instance `main`, or pattern-matching `switch`.
- **J7** — use only Aspose.Cells for Java and the JDK. No other Maven dependency, and no example-project
  helpers (`Utils.getSharedDataDir(...)`, `AsposeCellsExamples`, `RunExamples`); use plain file paths.
  Do not add `License.setLicense` unless the question is about licensing; without a license the library
  runs in evaluation mode.
- **J8** — when revising an answer, return it complete and reproduce **every** documentation URL the
  original cited. Preserve the original documentation URLs when repairing code; compare them before
  presenting the revision. Add a URL only from `cells-java` evidence retrieved in this session.
- **J9** — run unattended, because `javac` cannot see what happens at run time: a program that reads a
  workbook takes its path from `args[0]` when given and otherwise **creates the sample workbook it
  needs** (with `new Workbook()`, the cells it reads, and `save`) before loading it; it never waits for
  console input. Write outputs to a declared folder that the program creates
  (`Files.createDirectories`). Choose the output format explicitly and consistently: the file extension
  must match the `SaveFormat` constant or the save options passed to `save` (`.pdf` with
  `SaveFormat.PDF` or `PdfSaveOptions`, `.html` with `SaveFormat.HTML` or `HtmlSaveOptions`, `.png`
  with `ImageOrPrintOptions.setImageType(ImageType.PNG)` and `SheetRender`). Formula results come from
  `workbook.calculateFormula()` before reading `cell.getStringValue()` or `getValue()`.

Check once more before answering: does a "how do I" question have a code example at all, and does each
block have one public class with `main`, explicit imports with no `java.awt.Color`/`Font` mix-up, every
identifier declared, `throws Exception` where needed, and nothing deprecated or raw? Does every program
follow J9 — its own sample input, a created output folder, and a format that matches its extension?
A compiler error is a failed answer even when the Aspose.Cells API usage is correct — and so is no code
at all.
