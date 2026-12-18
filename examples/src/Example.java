import com.aspose.cells.PdfSaveOptions;
import com.aspose.cells.SaveFormat;
import com.aspose.cells.Workbook;

// Compilation fixture. Build verification does not execute this program.
public class Example {
    public static void main(String[] args) throws Exception {
        Workbook workbook = new Workbook();
        workbook.getWorksheets().get(0).getCells().get("A1").putValue("Hello, Aspose.Cells!");
        workbook.save("output.xlsx", SaveFormat.XLSX);
        workbook.save("output.pdf", new PdfSaveOptions());
    }
}
