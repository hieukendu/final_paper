import vn.pipeline.Annotation;
import vn.pipeline.VnCoreNLP;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Base64;

/** One stable text digest per line; base64 preserves tabs/newlines/Unicode. */
public class SegmentBatch {
    public static void main(String[] args) throws Exception {
        VnCoreNLP pipeline = new VnCoreNLP(new String[]{"wseg"});
        try (BufferedReader in = Files.newBufferedReader(Paths.get(args[0]), StandardCharsets.UTF_8);
             BufferedWriter out = Files.newBufferedWriter(Paths.get(args[1]), StandardCharsets.UTF_8)) {
            String line;
            int n = 0;
            while ((line = in.readLine()) != null) {
                String[] pieces = line.split("\t", 2);
                String text = new String(Base64.getDecoder().decode(pieces[1]), StandardCharsets.UTF_8);
                Annotation a = new Annotation(text);
                pipeline.annotate(a);
                String segmented = a.getWordSegmentedText().replaceAll("\\s+", " ").trim();
                if (segmented.isEmpty() && !text.isEmpty()) {
                    throw new IllegalStateException("Empty word segmentation for " + pieces[0]);
                }
                out.write(pieces[0] + "\t" + Base64.getEncoder().encodeToString(segmented.getBytes(StandardCharsets.UTF_8)));
                out.newLine();
                if (++n % 10000 == 0) System.err.println("SEGMENTED " + n);
            }
        }
    }
}
