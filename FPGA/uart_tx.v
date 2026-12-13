`timescale 1ns / 1ps

module uart_tx (
    input wire clk,
    input wire start,
    input wire [7:0] data,

    output reg tx = 1,
    output reg busy = 0,
    output reg done = 0
);

    localparam CLKS_PER_BIT = 868;

    reg [9:0] shift_reg = 10'h3FF;
    reg [9:0] counter = 0;
    reg [3:0] bit_index = 0;

    always @(posedge clk) begin

        done <= 0;

        if (!busy) begin

            tx <= 1;

            if (start) begin

                shift_reg <= {1'b1, data, 1'b0};

                tx <= 0;
                counter <= 0;
                bit_index <= 0;
                busy <= 1;

            end

        end else begin

            if (counter == CLKS_PER_BIT - 1) begin

                counter <= 0;

                if (bit_index == 9) begin

                    busy <= 0;
                    done <= 1;
                    tx <= 1;

                end else begin

                    bit_index <= bit_index + 1;

                    tx <= shift_reg[1];

                    shift_reg <= {
                        1'b1, shift_reg[9:1]
                    };

                end

            end else begin

                counter <= counter + 1;

            end
        end
    end

endmodule
