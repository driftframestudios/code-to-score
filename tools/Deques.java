import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.NoSuchElementException;
import java.util.Scanner;
import java.util.StringJoiner;

// Run with the Python fixture on standard input. Time is measured in sample frames.
class Deques {
    static String melody(String action, int step, int[] input) {
        var take = new ArrayDeque<Integer>();
        for (int pitch : input) take.addLast(pitch);
        var player = take;
        if (action.equals("rebind")) take = new ArrayDeque<>(take);
        take.removeLast();
        var events = new StringJoiner(" ");
        for (int i = 0; i <= input.length; i++) {
            int note = player.removeFirst();
            events.add(i * step + ":" + note);
            player.addLast(note);
        }
        return events.toString();
    }

    static String queue(String policy, int beat, int[] input) {
        var slots = new ArrayDeque<Integer>(2);
        slots.addLast(input[0]);
        slots.addLast(input[1]);
        // The score, not the initial capacity, sets the two-place limit.
        var events = new StringJoiner(" ");
        for (int i = 4; i < 8; i++) {
            if (i == 7) slots.addLast(input[0]);
            Integer next = policy.equals("stack") ? slots.pollLast() : slots.pollFirst();
            events.add(i * beat + ":" + (next == null ? "-" : next));
            if (i == 4 && !policy.equals("drop")) slots.addLast(input[2]);
        }
        return events.toString();
    }

    public static void main(String[] args) {
        var empty = new ArrayDeque<Integer>();
        if (empty.pollFirst() != null) throw new AssertionError("Expected a rest");
        try {
            empty.removeFirst();
            throw new AssertionError("Expected an empty deque exception");
        } catch (NoSuchElementException expected) {
            System.out.println("On empty: pollFirst returns null, removeFirst throws");
        }
        var lines = new Scanner(System.in);
        var pending = new java.util.HashSet<>(java.util.List.of("rebind", "remove", "wait", "stack", "drop"));
        while (lines.hasNextLine()) {
            String[] fields = lines.nextLine().split(" [|] ", 2);
            String[] score = fields[0].split(" ");
            String name = score[0];
            if (!pending.remove(name)) throw new AssertionError("Unexpected take: " + name);
            int step = Integer.parseInt(score[1]);
            int[] notes = Arrays.stream(score, 2, score.length).mapToInt(Integer::parseInt).toArray();
            String result = switch (name) {
                case "rebind", "remove" -> melody(name, step, notes);
                default -> queue(name, step, notes);
            };
            if (!result.equals(fields[1])) {
                throw new AssertionError(name + " expected " + fields[1] + ", got " + result);
            }
            System.out.println(name + " " + result);
        }
        if (!pending.isEmpty()) throw new AssertionError("Missing takes: " + pending);
    }
}
