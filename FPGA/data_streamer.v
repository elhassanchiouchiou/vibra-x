`timescale 1ns / 1ps

module data_streamer (
    input wire clk,
    input wire sample_valid,

    input wire signed [12:0] x_filtered,
    input wire signed [12:0] y_filtered,
    input wire signed [12:0] z_filtered,

    input wire [15:0] rms_value,
    input wire [15:0] peak_value,

    output wire uart_out
);

    reg [7:0] packet [0:14];

    reg [15:0] sample_id = 0;

    wire [15:0] x16;
    wire [15:0] y16;
    wire [15:0] z16;

    assign x16 = {
        {3{x_filtered[12]}}, x_filtered
    };

    assign y16 = {
        {3{y_filtered[12]}}, y_filtered
    };

    assign z16 = {
        {3{z_filtered[12]}}, z_filtered
    };

    reg uart_start = 0;
    reg [7:0] uart_data = 0;

    wire uart_busy;
    wire uart_done;

    reg [3:0] byte_index = 0;
    reg [1:0] state = 0;

    uart_tx UART (
        .clk(clk),
        .start(uart_start),
        .data(uart_data),
        .tx(uart_out),
        .busy(uart_busy),
        .done(uart_done)
    );

    always @(posedge clk) begin

        uart_start <= 0;

        if (sample_valid)
            sample_id <= sample_id + 1;

        case (state)

            // Capture new measurements

            0: begin

                if (sample_valid) begin

                    packet[0] <= 8'hAA;
                    packet[1] <= 8'h55;

                    packet[2] <= sample_id[7:0];
                    packet[3] <= sample_id[15:8];

                    packet[4] <= x16[7:0];
                    packet[5] <= x16[15:8];

                    packet[6] <= y16[7:0];
                    packet[7] <= y16[15:8];

                    packet[8] <= z16[7:0];
                    packet[9] <= z16[15:8];

                    packet[10] <= rms_value[7:0];
                    packet[11] <= rms_value[15:8];

                    packet[12] <= peak_value[7:0];
                    packet[13] <= peak_value[15:8];

                    packet[14] <=
                        sample_id[7:0] ^
                        sample_id[15:8] ^
                        x16[7:0] ^
                        x16[15:8] ^
                        y16[7:0] ^
                        y16[15:8] ^
                        z16[7:0] ^
                        z16[15:8] ^
                        rms_value[7:0] ^
                        rms_value[15:8] ^
                        peak_value[7:0] ^
                        peak_value[15:8];

                    byte_index <= 0;
                    state <= 1;

                end
            end

            // Start UART byte

            1: begin

                if (!uart_busy) begin

                    uart_data <= packet[byte_index];
                    uart_start <= 1;

                    state <= 2;

                end
            end

            // Wait for transmission

            2: begin

                if (uart_done) begin

                    if (byte_index == 14) begin

                        state <= 0;

                    end else begin

                        byte_index <= byte_index + 1;
                        state <= 1;

                    end
                end
            end

            default: state <= 0;

        endcase
    end

endmodule
