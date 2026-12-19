import com.sun.jdi.*;
import com.sun.jdi.connect.*;
import com.sun.jdi.event.*;
import com.sun.jdi.request.*;
import javax.tools.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Compiles the playground or a problem submission, then steps the local debug VM. */
public final class LabTrace {
    private static int maxSteps;
    private static final int MAX_BYTES = 32768;
    private static int steps;
    private static PrintWriter records;

    private static String encode(String value) {
        return Base64.getEncoder().encodeToString(value.getBytes(StandardCharsets.UTF_8));
    }
    private static String clip(String s) {
        return s.length() <= 110 ? s : s.substring(0,107) + "...";
    }

    // Access fields without invoking the student's toString(), getters or stream methods.
    private static Value field(ObjectReference obj, String name) {
        Field f = obj.referenceType().fieldByName(name);
        return f == null ? null : obj.getValue(f);
    }
    private static String array(ArrayReference a, int n, int depth) {
        int len = Math.min(n, a.length());
        StringJoiner out = new StringJoiner(", ", "[", "]");
        for (Value v : a.getValues(0,Math.min(12,len))) out.add(show(v,depth+1));
        if (len>12) out.add("…");
        return out.toString();
    }
    private static String show(Value value, int depth) {
        if (value==null) return "null";
        if (value instanceof StringReference s) return "\"" + clip(s.value()).replace("\n","\\n") + "\"";
        if (value instanceof PrimitiveValue) return value.toString();
        if (depth>2) return "…";
        if (value instanceof ArrayReference a) return array(a,a.length(),depth);
        ObjectReference obj = (ObjectReference)value;
        String type = obj.referenceType().name();
        switch (type) {
            case "java.lang.Integer", "java.lang.Double", "java.lang.Boolean", "java.lang.Long",
                 "java.lang.Float", "java.lang.Short", "java.lang.Byte", "java.lang.Character":
                return show(field(obj,"value"),depth+1);
            case "java.util.ArrayList":
                if (field(obj,"elementData") instanceof ArrayReference data &&
                    field(obj,"size") instanceof IntegerValue size) return array(data,size.value(),depth);
                break;
            case "java.util.HashMap", "java.util.LinkedHashMap":
                StringJoiner out = new StringJoiner(", ", "{", "}");
                int count=0;
                if (field(obj,"table") instanceof ArrayReference buckets) {
                    for (Value item : buckets.getValues(0,Math.min(64,buckets.length()))) {
                        while (item instanceof ObjectReference node) {
                            if (count++>=8) return out.add("…").toString();
                            out.add(show(field(node,"key"),depth+1)+"="+show(field(node,"value"),depth+1));
                            item=field(node,"next");
                        }
                    }
                    if (buckets.length()>64) out.add("…");
                }
                return out.toString();
            case "java.util.HashSet", "java.util.LinkedHashSet":
                return "size " + show(field((ObjectReference)field(obj,"map"),"size"),depth+1);
            default:
                if (type.startsWith("Main") || type.startsWith("Solution")) {
                    StringJoiner fields=new StringJoiner(", ","{","}");
                    int n=0;
                    for (Field f : obj.referenceType().visibleFields()) {
                        if (!f.isStatic() && !f.isSynthetic() && ++n<=5)
                            fields.add(f.name()+"="+show(obj.getValue(f),depth+1));
                    }
                    return fields.toString();
                }
        }
        return "<"+type.substring(type.lastIndexOf('.')+1)+">";
    }
    private static void capture(ThreadReference thread, Location where) {
        if (steps >= maxSteps || where.lineNumber()<1) return;
        String name = where.method().name();
        if (name.startsWith("lambda$") || name.equals("<clinit>")) return;
        StringBuilder row=new StringBuilder().append(where.lineNumber()).append('\t').append(encode(name));
        try {
            StackFrame frame=thread.frame(0);
            var locals=frame.visibleVariables();
            var values=frame.getValues(locals);
            int count=0;
            for (LocalVariable var : locals) {
                if (var.name().equals("args") && name.equals("main")) continue;
                if (++count>20) break;
                String rendered;
                try {rendered=clip(show(values.get(var),0));}
                catch (RuntimeException ex) {rendered="…";}
                String type=var.typeName().replace("java.lang.","").replace("java.util.","");
                row.append('\t').append(encode(var.name())).append('\t').append(encode(type))
                   .append('\t').append(encode(rendered));
            }
        } catch (IncompatibleThreadStateException | AbsentInformationException ignored) {}
        records.println(row);
        steps++;
    }

    private static Thread drain(InputStream in,String file) {
        Thread t=new Thread(()->{
            try (OutputStream sink=Files.newOutputStream(Path.of(file))) {
                byte[] buf=new byte[4096];
                int remaining=MAX_BYTES,n;
                while ((n=in.read(buf))!=-1) {
                    int size=Math.min(n,remaining);
                    sink.write(buf,0,size);
                    remaining-=size;
                }
                if (remaining==0) sink.write("\n…".getBytes(StandardCharsets.UTF_8));
            } catch(IOException ignored) {}
        });
        t.setDaemon(true);
        t.start();
        return t;
    }

    private static boolean compile(String source) throws Exception {
        JavaCompiler compiler=ToolProvider.getSystemJavaCompiler();
        if (compiler==null) throw new IOException("A JDK with javac is required.");
        DiagnosticCollector<JavaFileObject> diags=new DiagnosticCollector<>();
        try (var files=compiler.getStandardFileManager(diags,Locale.ENGLISH,StandardCharsets.UTF_8)) {
            var opts=List.of("-g","-proc:none","-encoding","UTF-8","-d",".");
            var units=files.getJavaFileObjects(source);
            boolean ok=compiler.getTask(null,files,diags,opts,null,units).call();
            if (!ok) {
                for (var d:diags.getDiagnostics()) if (d.getKind()==Diagnostic.Kind.ERROR) {
                    Files.writeString(Path.of("compile.txt"), d.getLineNumber()+"\n"+d.getMessage(Locale.ENGLISH));
                    break;
                }
            }
            return ok;
        }
    }

    public static void main(String[] args) throws Exception {
        String source = args[0];
        maxSteps = Integer.parseInt(args[1]);
        if (!compile(source)) return;
        LaunchingConnector connector=Bootstrap.virtualMachineManager().defaultConnector();
        Map<String,Connector.Argument> options=connector.defaultArguments();
        options.get("main").setValue("Main");
        options.get("options").setValue("-Xmx128m -Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8 -classpath .");
        VirtualMachine vm=connector.launch(options);
        Process child=vm.process();
        Thread out=drain(child.getInputStream(),"stdout.txt");
        Thread err=drain(child.getErrorStream(),"stderr.txt");
        Thread input=new Thread(()->{
            try (OutputStream pipe=child.getOutputStream()) { Files.copy(Path.of("stdin.txt"),pipe); }
            catch(IOException ignored){}
        });
        input.setDaemon(true);
        input.start();
        try (PrintWriter trace=new PrintWriter(Files.newBufferedWriter(Path.of("trace.tsv")))) {
            records=trace;
            EventRequestManager mgr=vm.eventRequestManager();
            MethodEntryRequest entry=mgr.createMethodEntryRequest();
            entry.addClassFilter("Main");
            entry.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
            entry.enable();
            StepRequest step=null;
            boolean finished=false;
            try {
                while (!finished) {
                    EventSet set=vm.eventQueue().remove();
                    for (Event ev:set) {
                        if (ev instanceof MethodEntryEvent m && m.method().name().equals("main")) {
                            entry.disable();
                            capture(m.thread(),m.location());
                            step=mgr.createStepRequest(m.thread(), StepRequest.STEP_LINE,StepRequest.STEP_INTO);
                            step.addClassFilter(source.equals("Solution.java") ? "Solution*" : "Main*");
                            step.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
                            step.enable();
                        } else if (ev instanceof StepEvent e) {
                            capture(e.thread(),e.location());
                            if (steps>=maxSteps && step!=null) step.disable();
                        } else if (ev instanceof VMDeathEvent || ev instanceof VMDisconnectEvent) {
                            finished=true;
                        }
                    }
                    if (!finished) set.resume();
                }
            } catch (VMDisconnectedException ignored) {}
            int status=child.waitFor();
            out.join(1000);err.join(1000);
            Files.writeString(Path.of("exit.txt"),String.valueOf(status));
        } finally {
            if (child.isAlive()) child.destroyForcibly();
        }
    }
}
