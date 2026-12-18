# Code rules — read before writing any Java code

**Read this file before you write a single line of Java. Do not start from memory of how Java examples usually look.**

For build verification, copy every fenced `java` block and compile it on its own, as the only source file of a
fresh project, with no other block and no surrounding prose available to it. A block that would be fine pasted
into an existing project can still fail here. The rules below exist because each one breaks a real build or a
real run.

> **These rules tell you _how_ to write code, not _whether_ to include it.** They are a style guide, not a
> reason to answer in prose. See J0.

## The build contract

Your code is compiled with exactly these settings. Nothing else is configured for you.

| Setting | Value | What it means for you |
| --- | --- | --- |
| JDK | 17 or newer | a current `javac` |
| `--release` | `17` | Java 17 language level and JDK 17 API only |
| Source file | `<PublicClassName>.java` | the block is the only file; its public class names the file |
| Lint | `-Xlint:deprecation,removal,unchecked,rawtypes` | these warnings are reported |
| `-Werror` | on | **every reported warning fails the build** |
| Dependencies | `com.aspose:aspose-cells:26.12` | nothing else is on the class path |

Compilation is required but does not make the example right: the program must also run on its own and
write the file the question asks for (see J9).

## Pre-flight checklist

Before you emit a `java` block, confirm all eight:

- [ ] The question asked how to do something, and you are in fact giving a code example (J0).
- [ ] It has exactly one `public class`, with `public static void main(String[] args) throws Exception`, and no `package` line.
- [ ] Every type it uses is imported with an explicit single-type import at the top of **this** block, from its real package; `Color` and `Font` come from `com.aspose.cells` (J2).
- [ ] Every identifier it references is declared inside **this** block — including `dataDir`, `sourceDir` and `outputDir`, which documentation fragments use.
- [ ] Every method that calls Aspose.Cells or opens files declares `throws Exception`.
- [ ] Its own classes do not reuse Aspose.Cells type names.
- [ ] It uses no deprecated API and no raw generic type.
- [ ] It runs unattended: it creates (or takes from `args[0]`) the workbook it reads, creates its output folder, and saves in a format that matches the file extension (J9).

## Rules

### J0 — Still include the code

If the question asks how to perform a task, answer it with a working Java example. Do not drop to a
prose-only description to avoid the risk of a compiler error, and do not reduce an example to a
fragment, a single method signature or a bulleted list of type names for the same reason.

Prose alone is the right answer in one case only: when the question is genuinely conceptual — "what is
X", "what is the difference between X and Y" — and a code example would not be the natural response.

WRONG shape of answer for *"How do I convert an Excel file to PDF?"*:

> Load the file into a `Workbook` and call `save` with `SaveFormat.PDF`. See the conversion guide.

Correct, cited, and useless to someone who wanted the call. Give them the call:

```java
import com.aspose.cells.SaveFormat;
import com.aspose.cells.Workbook;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

public class ConvertExcelToPdf {
    public static void main(String[] args) throws Exception {
        Path outputDir = Paths.get("output");
        Files.createDirectories(outputDir);
        String input = args.length > 0 ? args[0] : createSample(outputDir.resolve("sample.xlsx").toString());

        Workbook workbook = new Workbook(input);
        workbook.save(outputDir.resolve("output.pdf").toString(), SaveFormat.PDF);
    }

    static String createSample(String path) throws Exception {
        Workbook sample = new Workbook();
        sample.getWorksheets().get(0).getCells().get("A1").putValue("Hello, Aspose.Cells!");
        sample.save(path, SaveFormat.XLSX);
        return path;
    }
}
```

### J1 — One complete program per block

Each block is compiled alone, as `<PublicClassName>.java`. It needs exactly one top-level `public class`
with `public static void main(String[] args) throws Exception`, and no `package` line.

WRONG — a documentation fragment (statements outside any class):

```text
Workbook workbook = new Workbook(dataDir + "book1.xls");
workbook.save(dataDir + "output.pdf", SaveFormat.PDF);
```

WRONG — two public classes in one block, or a helper class declared `public`:

```text
public class CreateChart { ... }
public class ChartData { ... }   // second public class: compiler error
```

RIGHT: one public class; helpers are `static` nested types or non-public top-level types after it.

### J2 — Explicit imports from the real packages

Import every type with a single-type import. The spreadsheet API lives in `com.aspose.cells`, which has
its own `Color` and `Font`. `java.awt.Color` and `java.awt.Font` do not fit `Font.setColor` or
`Style.getFont()`, and importing both a `com.aspose.cells` type and a `java.awt` type of the same simple
name is a compiler error.

WRONG:

```text
import com.aspose.cells.*;          // wildcard
import java.awt.Color;              // wrong Color for Font.setColor(com.aspose.cells.Color)
...
font.setColor(Color.RED);           // Color.RED does not exist on com.aspose.cells.Color
```

RIGHT:

```java
import com.aspose.cells.BackgroundType;
import com.aspose.cells.Cell;
import com.aspose.cells.Color;
import com.aspose.cells.Font;
import com.aspose.cells.SaveFormat;
import com.aspose.cells.Style;
import com.aspose.cells.Workbook;
import java.nio.file.Files;
import java.nio.file.Paths;

public class FormatHeaderCell {
    public static void main(String[] args) throws Exception {
        Files.createDirectories(Paths.get("output"));
        Workbook workbook = new Workbook();
        Cell cell = workbook.getWorksheets().get(0).getCells().get("A1");
        cell.putValue("Quarterly sales");

        Style style = cell.getStyle();
        Font font = style.getFont();
        font.setBold(true);
        font.setColor(Color.getRed());
        style.setForegroundColor(Color.getYellow());
        style.setPattern(BackgroundType.SOLID);
        cell.setStyle(style);

        workbook.save("output/formatted.xlsx", SaveFormat.XLSX);
    }
}
```

### J3 — Declare everything the block uses

Documentation examples start from `String dataDir = "./";` (or use `sourceDir`/`outputDir`) and open
files such as `book1.xls` that ship with the examples project. Declare every variable in the block and
make the input exist (J9). Do not rely on a variable or import shown in an earlier block of the same
answer.

WRONG:

```text
Workbook workbook = new Workbook(dataDir + "book1.xls");   // dataDir undeclared; book1.xls not provided
```

### J4 — Declare checked exceptions

Aspose.Cells constructors and `save` declare `throws Exception`. `main` and every helper that calls them
or opens files must declare `throws Exception` too.

WRONG:

```text
static void save(Workbook workbook) {        // unreported exception java.lang.Exception
    workbook.save("output/out.xlsx");
}
```

### J5 — Do not reuse Aspose.Cells type names

A public class named `Workbook`, `Chart` or `Style` hides the library type of the same name and breaks
the program's own imports. Name the class after the task: `CreateColumnChart`, `ApplyCellStyle`.

### J6 — No warnings: deprecated APIs, raw types, Java 17

With `-Werror`, a deprecated or for-removal call, a raw generic type or an unchecked conversion fails the
build. Use the typed collection accessors (`workbook.getWorksheets().get(i)`, `cells.get("A1")`)
instead of raw iterators, and keep to Java 17 syntax: no unnamed classes, instance `main`, or
pattern-matching `switch`.

WRONG:

```text
java.util.Iterator it = cells.iterator();   // raw type: rawtypes warning, build fails
```

If documentation shows an API that the compiler reports as deprecated, look up the current member with
`get_symbol` and use it instead of suppressing the warning.

### J7 — Only Aspose.Cells and the JDK

No other dependency (no Apache POI, JDBC drivers, JSON libraries) and no helpers from the examples project
(`Utils.getSharedDataDir(ClassName.class)`, `AsposeCellsExamples`, `RunExamples`). Use plain paths.
Leave out `License.setLicense(...)` unless the question is about licensing: without a license the
library runs in evaluation mode, which is enough for the example.

### J8 — Keep citations when revising

When you repair or revise an answer, return the whole answer and reproduce every documentation URL the
original cited (`docs.aspose.com/cells/java/...`, `reference.aspose.com/cells/java/...` with member
anchors). Add a URL only from `cells-java` evidence retrieved in this session.

### J9 — Runs unattended and writes what was asked

`javac` checks types, not files. The program must also run on its own:

- **Input.** A program that reads a workbook takes the path from `args[0]` when given; otherwise it
  creates the sample it needs (`new Workbook()`, the cells and values it reads, `save`) and loads that.
  Never wait for console input.
- **Output folder.** Declare it and create it (`Files.createDirectories(Paths.get("output"))`) before
  saving.
- **Format.** The output extension must match what you save: `.xlsx`/`SaveFormat.XLSX`,
  `.pdf`/`SaveFormat.PDF` or `PdfSaveOptions`, `.html`/`SaveFormat.HTML` or `HtmlSaveOptions`,
  `.csv`/`SaveFormat.CSV`. Images come from `SheetRender` with `ImageOrPrintOptions` and
  `setImageType(ImageType.PNG)` (or JPEG, TIFF, SVG…), one call to `toImage(page, path)` per page.
- **Formulas.** Call `workbook.calculateFormula()` before reading a formula's result.

RIGHT — render each page of the first worksheet to PNG:

```java
import com.aspose.cells.ImageOrPrintOptions;
import com.aspose.cells.ImageType;
import com.aspose.cells.SaveFormat;
import com.aspose.cells.SheetRender;
import com.aspose.cells.Workbook;
import com.aspose.cells.Worksheet;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

public class RenderWorksheetToPng {
    public static void main(String[] args) throws Exception {
        Path outputDir = Paths.get("output");
        Files.createDirectories(outputDir);
        String input = args.length > 0 ? args[0] : createSample(outputDir.resolve("sample.xlsx").toString());

        Workbook workbook = new Workbook(input);
        Worksheet sheet = workbook.getWorksheets().get(0);
        ImageOrPrintOptions options = new ImageOrPrintOptions();
        options.setImageType(ImageType.PNG);
        SheetRender render = new SheetRender(sheet, options);
        for (int page = 0; page < render.getPageCount(); page++) {
            render.toImage(page, outputDir.resolve("sheet-page-" + (page + 1) + ".png").toString());
        }
    }

    static String createSample(String path) throws Exception {
        Workbook sample = new Workbook();
        for (int row = 0; row < 10; row++) {
            sample.getWorksheets().get(0).getCells().get(row, 0).putValue("Item " + (row + 1));
            sample.getWorksheets().get(0).getCells().get(row, 1).putValue((row + 1) * 10);
        }
        sample.save(path, SaveFormat.XLSX);
        return path;
    }
}
```

RIGHT — set a formula and read its calculated result:

```java
import com.aspose.cells.Cells;
import com.aspose.cells.SaveFormat;
import com.aspose.cells.Workbook;
import java.nio.file.Files;
import java.nio.file.Paths;

public class CalculateFormula {
    public static void main(String[] args) throws Exception {
        Files.createDirectories(Paths.get("output"));
        Workbook workbook = new Workbook();
        Cells cells = workbook.getWorksheets().get(0).getCells();
        cells.get("A1").putValue(15);
        cells.get("A2").putValue(27);
        cells.get("A3").setFormula("=SUM(A1:A2)");

        workbook.calculateFormula();
        System.out.println("A3 = " + cells.get("A3").getStringValue());
        workbook.save("output/formula.xlsx", SaveFormat.XLSX);
    }
}
```
